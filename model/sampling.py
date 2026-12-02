"""From-scratch next-token sampling and anti-repetition controls.

Shared by both the LLMs Unplugged N-gram Dice Book and the 5-Head Transformer
so kids can compare Greedy ('Robot') vs. Weighted Dice Roll ('Storyteller')
vs. High Temperature ('Silly') on an equal footing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Literal, Optional, Sequence, Tuple

import torch
import torch.nn.functional as F

from model.tokenizer import WholeWordTokenizer


@dataclass
class TokenCandidate:
    token_id: int
    token: str
    probability: float


def mask_special_logits(
    logits: torch.Tensor,
    tokenizer: WholeWordTokenizer,
    allow_eos: bool = False,
) -> torch.Tensor:
    """Set special control tokens to -inf so kids only see real story words."""
    masked = logits.clone()
    for special_id in (tokenizer.pad_id, tokenizer.unk_id, tokenizer.bos_id):
        masked[special_id] = float("-inf")
    if not allow_eos:
        masked[tokenizer.eos_id] = float("-inf")
    return masked


def apply_repetition_penalty(
    logits: torch.Tensor,
    recent_ids: Sequence[int],
    penalty: float = 1.2,
    window: int = 16,
) -> torch.Tensor:
    """Apply CTRL-style repetition penalty over recent tokens."""
    if penalty <= 1.0 or not recent_ids:
        return logits

    adjusted = logits.clone()
    seen = set(recent_ids[-window:])
    for tok_id in seen:
        if 0 <= tok_id < adjusted.numel():
            val = adjusted[tok_id]
            if torch.isfinite(val):
                adjusted[tok_id] = val / penalty if val > 0 else val * penalty
    return adjusted


def top_k_candidates(
    logits: torch.Tensor,
    tokenizer: WholeWordTokenizer,
    k: int = 5,
    temperature: float = 1.0,
) -> List[TokenCandidate]:
    """Convert raw logits into the top-k readable word candidates and probabilities."""
    safe_temp = max(temperature, 1e-3)
    probs = F.softmax(logits / safe_temp, dim=-1)
    top_probs, top_ids = torch.topk(probs, k=min(k, probs.numel()))
    candidates: List[TokenCandidate] = []
    for prob_val, idx_val in zip(top_probs.tolist(), top_ids.tolist()):
        tok = tokenizer.id_to_token[idx_val]
        candidates.append(TokenCandidate(token_id=idx_val, token=tok, probability=float(prob_val)))
    return candidates


def sample_next_token(
    logits: torch.Tensor,
    tokenizer: WholeWordTokenizer,
    temperature: float = 0.8,
    top_k: int = 40,
    recent_ids: Optional[Sequence[int]] = None,
    repetition_penalty: float = 1.2,
    seed: Optional[int] = None,
    selection_mode: Literal["most_likely", "sample"] = "most_likely",
) -> Tuple[int, str, List[TokenCandidate]]:
    """Choose a single next token from logits.

    ``most_likely`` is deliberately the default: the returned token is always
    the first item in the returned candidate list.  ``sample`` is opt-in for
    lessons that demonstrate weighted dice rolls.

    Returns:
        (chosen_token_id, chosen_token_str, top_5_overall_candidates)
    """
    filtered = mask_special_logits(logits, tokenizer, allow_eos=False)
    filtered = apply_repetition_penalty(
        filtered, recent_ids=recent_ids or (), penalty=repetition_penalty
    )

    if selection_mode not in {"most_likely", "sample"}:
        raise ValueError("selection_mode must be 'most_likely' or 'sample'")

    if temperature <= 0.05:
        # Greedy decoding ("Robot Mode"): always picks the single highest logit.
        probs = F.softmax(filtered, dim=-1)
        chosen_id = int(torch.argmax(filtered).item())
        top_probs, top_ids = torch.topk(probs, k=min(5, probs.numel()))
        top_list = [
            TokenCandidate(
                token_id=int(tid),
                token=tokenizer.id_to_token[int(tid)],
                probability=float(p),
            )
            for p, tid in zip(top_probs.tolist(), top_ids.tolist())
        ]
        return chosen_id, tokenizer.id_to_token[chosen_id], top_list

    scaled = filtered / temperature
    # These are the real model probabilities across its entire vocabulary.
    # They power every normal Arena display and are intentionally calculated
    # before any top-k sampling filter is applied.
    full_probs = F.softmax(scaled, dim=-1)

    # Top-k is a *sampling* teaching tool.  It must not change the default
    # greedy result or make a top-five display look more certain than the
    # model really is.
    sampling_probs = full_probs
    if selection_mode == "sample" and top_k > 0 and top_k < scaled.numel():
        # Retain exactly the selected indices even when values tie at the
        # boundary, rather than accidentally widening the sampling pool.
        top_vals, top_ids = torch.topk(scaled, k=top_k)
        truncated = torch.full_like(scaled, float("-inf"))
        sampling_probs = F.softmax(truncated.scatter(0, top_ids, top_vals), dim=-1)

    generator = None
    if seed is not None:
        generator = torch.Generator(device=full_probs.device)
        generator.manual_seed(seed)

    # The application promises that its default prediction is reproducible and
    # agrees with the first displayed candidate.  Sampling remains available
    # only when a caller explicitly asks for the classroom dice-roll demo.
    if selection_mode == "most_likely":
        chosen_id = int(torch.argmax(full_probs).item())
    else:
        chosen_id = int(torch.multinomial(sampling_probs, num_samples=1, generator=generator).item())

    top_probs, top_ids = torch.topk(full_probs, k=min(5, full_probs.numel()))
    top_list = [
        TokenCandidate(
            token_id=int(tid),
            token=tokenizer.id_to_token[int(tid)],
            probability=float(p),
        )
        for p, tid in zip(top_probs.tolist(), top_ids.tolist())
    ]
    return chosen_id, tokenizer.id_to_token[chosen_id], top_list
