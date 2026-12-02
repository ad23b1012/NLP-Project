"""From-scratch 5-Head Story Transformer with Direct Logit Attribution (DLA).

Built purely with PyTorch primitives (no Hugging Face AutoModel) so every layer,
attention head, embedding vector, and sampling step can be inspected live
inside the educational Scratch/TurboWarp game.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Dict, List, Literal, Optional, Sequence, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from model.sampling import (
    apply_repetition_penalty,
    mask_special_logits,
    sample_next_token,
    top_k_candidates,
)
from model.tokenizer import WholeWordTokenizer


@dataclass
class StoryTransformerConfig:
    vocab_size: int = 4096
    n_layers: int = 4
    n_heads: int = 5
    d_model: int = 320
    max_seq_len: int = 256
    dropout: float = 0.1

    def __post_init__(self) -> None:
        if self.d_model % self.n_heads != 0:
            raise ValueError(
                f"d_model ({self.d_model}) must be divisible by n_heads ({self.n_heads})."
            )

    @property
    def d_head(self) -> int:
        return self.d_model // self.n_heads


class CausalSelfAttention(nn.Module):
    """Multi-head causal self-attention with per-head DLA and live head muting."""

    def __init__(self, config: StoryTransformerConfig):
        super().__init__()
        self.n_heads = config.n_heads
        self.d_model = config.d_model
        self.d_head = config.d_head
        self.dropout_p = config.dropout

        self.c_attn = nn.Linear(config.d_model, 3 * config.d_model)
        self.c_proj = nn.Linear(config.d_model, config.d_model)
        self.attn_dropout = nn.Dropout(config.dropout)
        self.resid_dropout = nn.Dropout(config.dropout)

        causal_mask = torch.tril(torch.ones(config.max_seq_len, config.max_seq_len))
        self.register_buffer(
            "causal_mask",
            causal_mask.view(1, 1, config.max_seq_len, config.max_seq_len),
            persistent=False,
        )

    def forward(
        self,
        x: torch.Tensor,
        return_details: bool = False,
        muted_head_indices: Optional[Sequence[int]] = None,
        head_keep_mask: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, Optional[torch.Tensor], Optional[dict]]:
        B, T, C = x.shape
        qkv = self.c_attn(x)
        q, k, v = qkv.split(self.d_model, dim=2)

        q = q.view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        k = k.view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        v = v.view(B, T, self.n_heads, self.d_head).transpose(1, 2)

        muted_set = set(muted_head_indices or ())

        # Fast path during training: PyTorch SDPA / FlashAttention.
        if not return_details and not muted_set and head_keep_mask is None:
            y = F.scaled_dot_product_attention(
                q,
                k,
                v,
                attn_mask=None,
                dropout_p=self.dropout_p if self.training else 0.0,
                is_causal=True,
            )
            y = y.transpose(1, 2).contiguous().view(B, T, C)
            out = self.resid_dropout(self.c_proj(y))
            return out, None, None

        # Explicit attention path for interpretability (attention weights + DLA + muting).
        scale = 1.0 / math.sqrt(self.d_head)
        att = (q @ k.transpose(-2, -1)) * scale
        mask = self.causal_mask[:, :, :T, :T]
        att = att.masked_fill(mask == 0, float("-inf"))
        attn_weights = F.softmax(att, dim=-1)
        attn_probs = self.attn_dropout(attn_weights)

        y_heads = attn_probs @ v  # (B, n_heads, T, d_head)

        if head_keep_mask is not None:
            y_heads = y_heads * head_keep_mask
        elif muted_set:
            y_heads = y_heads.clone()
            for h_idx in muted_set:
                if 0 <= h_idx < self.n_heads:
                    y_heads[:, h_idx, :, :] = 0.0

        attn_info: Optional[dict] = None
        if return_details:
            per_head_residuals = []
            for h_idx in range(self.n_heads):
                w_h = self.c_proj.weight[:, h_idx * self.d_head : (h_idx + 1) * self.d_head]
                r_h = F.linear(y_heads[:, h_idx, :, :], w_h, bias=None)
                per_head_residuals.append(r_h)
            v_norms = torch.linalg.vector_norm(v, dim=-1)  # (B, n_heads, T)
            attn_info = {
                "per_head_residuals": per_head_residuals,
                "val_attn_weights": attn_weights[:, :, -1, :] * v_norms,
            }

        y = y_heads.transpose(1, 2).contiguous().view(B, T, C)
        out = self.resid_dropout(self.c_proj(y))
        return out, attn_weights, attn_info


class MLP(nn.Module):
    """Feed-forward network inside each Transformer block."""

    def __init__(self, config: StoryTransformerConfig):
        super().__init__()
        self.c_fc = nn.Linear(config.d_model, 4 * config.d_model)
        self.gelu = nn.GELU()
        self.c_proj = nn.Linear(4 * config.d_model, config.d_model)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.dropout(self.c_proj(self.gelu(self.c_fc(x))))


class TransformerBlock(nn.Module):
    """Pre-LayerNorm Transformer decoder block."""

    def __init__(self, config: StoryTransformerConfig):
        super().__init__()
        self.ln_1 = nn.LayerNorm(config.d_model)
        self.attn = CausalSelfAttention(config)
        self.ln_2 = nn.LayerNorm(config.d_model)
        self.mlp = MLP(config)

    def forward(
        self,
        x: torch.Tensor,
        return_details: bool = False,
        muted_head_indices: Optional[Sequence[int]] = None,
        head_keep_mask: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, Optional[torch.Tensor], Optional[dict]]:
        attn_out, attn_weights, attn_info = self.attn(
            self.ln_1(x),
            return_details=return_details,
            muted_head_indices=muted_head_indices,
            head_keep_mask=head_keep_mask,
        )
        x = x + attn_out
        x = x + self.mlp(self.ln_2(x))
        return x, attn_weights, attn_info


class StoryTransformer(nn.Module):
    """4-layer, 5-head GPT-style story model with per-head logit attribution."""

    def __init__(self, config: StoryTransformerConfig):
        super().__init__()
        self.config = config

        self.tok_emb = nn.Embedding(config.vocab_size, config.d_model)
        self.pos_emb = nn.Embedding(config.max_seq_len, config.d_model)
        self.drop = nn.Dropout(config.dropout)
        self.blocks = nn.ModuleList([TransformerBlock(config) for _ in range(config.n_layers)])
        self.ln_f = nn.LayerNorm(config.d_model)
        self.lm_head = nn.Linear(config.d_model, config.vocab_size, bias=False)

        # Weight tying connects Word Neighbourhood embeddings directly to next-word voting.
        self.lm_head.weight = self.tok_emb.weight

        self.apply(self._init_weights)

    def _init_weights(self, module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def count_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters())

    def forward(
        self,
        idx: torch.Tensor,
        targets: Optional[torch.Tensor] = None,
        return_details: bool = False,
        muted_head_indices: Optional[Sequence[int]] = None,
        head_keep_mask: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, Optional[torch.Tensor], Optional[dict]]:
        B, T = idx.shape
        if T > self.config.max_seq_len:
            raise ValueError(
                f"Sequence length {T} exceeds max_seq_len {self.config.max_seq_len}."
            )

        pos = torch.arange(0, T, dtype=torch.long, device=idx.device)
        x = self.drop(self.tok_emb(idx) + self.pos_emb(pos))

        layer_states: List[torch.Tensor] = []
        last_attn_weights: Optional[torch.Tensor] = None
        last_attn_info: Optional[dict] = None

        for layer_idx, block in enumerate(self.blocks):
            is_last = layer_idx == len(self.blocks) - 1
            x, attn_w, attn_info = block(
                x,
                return_details=return_details and is_last,
                muted_head_indices=muted_head_indices,
                head_keep_mask=head_keep_mask,
            )
            if return_details:
                layer_states.append(x)
                if is_last:
                    last_attn_weights = attn_w
                    last_attn_info = attn_info

        x_final = self.ln_f(x)
        logits = self.lm_head(x_final)

        loss = None
        if targets is not None:
            loss = F.cross_entropy(
                logits.view(-1, logits.size(-1)),
                targets.view(-1),
                ignore_index=-100,
            )

        details = None
        if return_details:
            assert last_attn_info is not None
            details = {
                "attn_weights": last_attn_weights,
                "val_attn_weights": last_attn_info["val_attn_weights"],
                "per_head_residuals": last_attn_info["per_head_residuals"],
                "layer_states": layer_states,
            }

        return logits, loss, details

    @torch.no_grad()
    def step(
        self,
        prompt: str,
        tokenizer: WholeWordTokenizer,
        temperature: float = 0.8,
        top_k: int = 40,
        repetition_penalty: float = 1.2,
        muted_heads: Optional[Sequence[int]] = None,
        seed: Optional[int] = None,
        selection_mode: Literal["most_likely", "sample"] = "most_likely",
    ) -> dict:
        """Run one interpretable generation step exposing all 5 heads and 4 layers."""
        was_training = self.training
        self.eval()
        try:
            device = next(self.parameters()).device
            raw_tokens = tokenizer.tokenize_text(prompt)
            ids = tokenizer.encode(prompt, add_bos=True)
            if len(ids) > self.config.max_seq_len:
                keep = self.config.max_seq_len - 1
                ids = [tokenizer.bos_id] + ids[-keep:]
                raw_tokens = raw_tokens[-keep:]
            unknown_words = tokenizer.find_unknown_words(prompt)

            idx_tensor = torch.tensor([ids], dtype=torch.long, device=device)
            muted_1based = {h for h in (muted_heads or ()) if 1 <= h <= self.config.n_heads}
            muted_0based = [h - 1 for h in sorted(muted_1based)]

            logits, _, details = self.forward(
                idx_tensor,
                return_details=True,
                muted_head_indices=muted_0based,
            )
            assert details is not None

            final_logits = logits[0, -1, :].float().cpu()
            val_attn_weights = details["val_attn_weights"][0].float().cpu()  # (n_heads, T)
            per_head_residuals = details["per_head_residuals"]
            layer_states = details["layer_states"]

            active_heads = [h for h in range(self.config.n_heads) if (h + 1) not in muted_1based]
            head_logits_map: Dict[int, torch.Tensor] = {}
            if active_heads:
                # Residual-anchored DLA (0.50 baseline + full head residual) keeps each head
                # grammatical yet diverse enough to surface distinct specialist proposals.
                x_last_out = layer_states[-1][0, -1, :]
                active_res_sum = sum(per_head_residuals[h][0, -1, :] for h in active_heads)
                x_base = x_last_out - active_res_sum
                scale_factor = float(len(active_heads))
                for h_idx in active_heads:
                    x_head = 0.50 * x_base + scale_factor * per_head_residuals[h_idx][0, -1, :]
                    head_logits_map[h_idx] = self.lm_head(self.ln_f(x_head)).float().cpu()

            # Compute relative head strength ||r_h|| so kids see who shouted loudest.
            raw_norms = []
            for h_idx in range(self.config.n_heads):
                if (h_idx + 1) in muted_1based:
                    raw_norms.append(0.0)
                else:
                    r_vec = per_head_residuals[h_idx][0, -1, :].float()
                    raw_norms.append(float(torch.linalg.vector_norm(r_vec).item()))
            norm_total = max(1e-6, sum(raw_norms))

            story_tokens = [tokenizer.id_to_token[i] for i in ids]
            context_tokens = raw_tokens if len(raw_tokens) == len(ids) - 1 else story_tokens[1:]
            head_reports = []
            safe_head_temp = max(temperature, 0.25)
            for h_idx in range(self.config.n_heads):
                head_num = h_idx + 1
                if head_num in muted_1based:
                    head_reports.append(
                        {
                            "head": head_num,
                            "name": f"Head {head_num}",
                            "sleeping": True,
                            "top_word": "Zzz...",
                            "probability": 0.0,
                            "looked_at_word": "sleeping",
                            "looked_at_index": -1,
                            "attention_strength": 0.0,
                            "vote_weight": 0.0,
                            "token_attentions": [0.0] * len(context_tokens),
                            "top_candidates": [],
                        }
                    )
                    continue

                head_logits = apply_repetition_penalty(
                    mask_special_logits(head_logits_map[h_idx], tokenizer, allow_eos=False),
                    recent_ids=ids,
                    penalty=repetition_penalty,
                )
                cands = top_k_candidates(
                    head_logits,
                    tokenizer,
                    k=3,
                    temperature=safe_head_temp,
                )
                # Value-weighted attention over story tokens (excluding <bos> at index 0).
                if len(context_tokens) > 0:
                    raw_scores = val_attn_weights[h_idx, 1:].clamp(min=0.0)
                    total_w = float(raw_scores.sum().item())
                    norm_scores = raw_scores / total_w if total_w > 1e-8 else torch.ones_like(raw_scores) / len(raw_scores)
                    token_attns = [round(float(w) * 100.0, 1) for w in norm_scores.tolist()]

                    # Prefer alphabetic content words over punctuation sinks when picking focus label.
                    max_score = float(norm_scores.max().item())
                    best_rel = int(torch.argmax(norm_scores).item())
                    content_indices = [
                        i for i, tok in enumerate(context_tokens) if tokenizer.is_content_word(tok)
                    ]
                    if content_indices:
                        best_content = max(content_indices, key=lambda i: float(norm_scores[i].item()))
                        if float(norm_scores[best_content].item()) >= 0.2 * max_score:
                            best_rel = best_content

                    focus_word = context_tokens[best_rel]
                    focus_pct = round(float(norm_scores[best_rel].item()) * 100.0, 1)
                else:
                    best_rel = 0
                    focus_word = "start"
                    focus_pct = 100.0
                    token_attns = []

                head_reports.append(
                    {
                        "head": head_num,
                        "name": f"Head {head_num}",
                        "sleeping": False,
                        "top_word": cands[0].token,
                        "probability": round(cands[0].probability * 100.0, 1),
                        "looked_at_word": focus_word,
                        "looked_at_index": best_rel,
                        "attention_strength": focus_pct,
                        "vote_weight": round((raw_norms[h_idx] / norm_total) * 100.0, 1),
                        "token_attentions": token_attns,
                        "top_candidates": [
                            {"word": c.token, "probability": round(c.probability * 100.0, 1)}
                            for c in cands
                        ],
                    }
                )

            # Logit Lens across all 4 layers so students can watch predictions sharpen.
            layer_reports = []
            for l_idx, h_state in enumerate(layer_states):
                l_logits = self.lm_head(self.ln_f(h_state[0, -1, :])).float().cpu()
                clean_l = mask_special_logits(l_logits, tokenizer, allow_eos=False)
                l_cands = top_k_candidates(clean_l, tokenizer, k=3, temperature=max(temperature, 0.7))
                layer_reports.append(
                    {
                        "layer": l_idx + 1,
                        "top_word": l_cands[0].token,
                        "probability": round(l_cands[0].probability * 100.0, 1),
                        "top_candidates": [
                            {"word": c.token, "probability": round(c.probability * 100.0, 1)}
                            for c in l_cands
                        ],
                    }
                )

            # Generation must use the complete final distribution produced by the
            # Transformer.  A head's DLA readout is a useful explanation, but it
            # is not a separate model vote and must never narrow the candidate
            # pool or determine the generated word.
            chosen_id, chosen_word, overall_top = sample_next_token(
                final_logits,
                tokenizer=tokenizer,
                temperature=temperature,
                top_k=top_k,
                recent_ids=ids,
                repetition_penalty=repetition_penalty,
                seed=seed,
                selection_mode=selection_mode,
            )
            overall_top_dicts = [
                {"word": c.token, "probability": rounded_probability}
                for c in overall_top
                if (rounded_probability := round(c.probability * 100.0, 1)) > 0.0
            ]

            return {
                "mode": "transformer",
                "prompt": prompt,
                "chosen_word": chosen_word,
                "chosen_id": chosen_id,
                "selection_mode": selection_mode,
                "updated_story": tokenizer.append_token_to_story(prompt, chosen_word),
                "context_tokens": context_tokens,
                "unknown_words": unknown_words,
                "active_head_count": len(active_heads),
                "all_heads_sleeping": len(active_heads) == 0,
                "heads": head_reports,
                "overall_top": overall_top_dicts,
                "layers": layer_reports,
            }
        finally:
            if was_training:
                self.train()

    @torch.no_grad()
    def word_friends(
        self,
        word: str,
        tokenizer: WholeWordTokenizer,
        top_k: int = 5,
    ) -> List[dict]:
        """Compute cosine similarity and 2D PCA coordinates from trained embeddings."""
        tok_id = tokenizer.token_to_id.get(word.lower().strip())
        if tok_id is None:
            return []

        emb = self.tok_emb.weight.detach().float().cpu()
        norms = torch.linalg.vector_norm(emb, dim=-1, keepdim=True).clamp(min=1e-8)
        emb_unit = emb / norms

        target = emb_unit[tok_id]
        sims = emb_unit @ target  # (vocab_size,)

        valid_ids = [
            idx
            for idx, tok in enumerate(tokenizer.id_to_token)
            if idx != tok_id and tokenizer.is_content_word(tok)
        ]
        if not valid_ids:
            return []

        valid_tensor = torch.tensor(valid_ids, dtype=torch.long)
        valid_sims = sims[valid_tensor]
        top_vals, top_pos = torch.topk(valid_sims, k=min(top_k, len(valid_ids)))

        selected_ids = [tok_id] + [int(valid_tensor[p].item()) for p in top_pos.tolist()]
        sub_vecs = emb_unit[selected_ids]
        centered = sub_vecs - sub_vecs.mean(dim=0, keepdim=True)
        # Project onto top-2 principal directions anchored with the query word at (0, 0).
        _, _, vh = torch.linalg.svd(centered, full_matrices=False)
        coords_2d = centered @ vh[:2].T
        coords_2d = coords_2d - coords_2d[0:1]
        max_abs = float(coords_2d.abs().max().item()) or 1.0
        coords_scaled = (coords_2d / max_abs) * 140.0  # Fits inside Scratch stage (-240..240, -180..180)

        results = []
        for rank, (sim_val, pos_idx) in enumerate(zip(top_vals.tolist(), top_pos.tolist()), start=1):
            tid = int(valid_tensor[pos_idx].item())
            x_val, y_val = coords_scaled[rank].tolist()
            results.append(
                {
                    "word": tokenizer.id_to_token[tid],
                    "similarity": round(max(0.0, sim_val) * 100.0, 1),
                    "x": round(x_val, 1),
                    "y": round(y_val, 1),
                }
            )
        return results

    def to_checkpoint(self, tokenizer_path: str) -> dict:
        return {
            "config": asdict(self.config),
            "tokenizer_path": tokenizer_path,
            "model_state": self.state_dict(),
        }

    @classmethod
    def from_checkpoint(
        cls,
        ckpt: dict,
        device: Optional[torch.device] = None,
    ) -> "StoryTransformer":
        config = StoryTransformerConfig(**ckpt["config"])
        model = cls(config)
        model.load_state_dict(ckpt["model_state"])
        if device is not None:
            model.to(device)
        return model
