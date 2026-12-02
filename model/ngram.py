"""From-scratch LLMs Unplugged N-Gram ('Dice Book') language model.

Implements word-count tally tables (unigram, bigram, trigram, skip-bigram)
plus a co-occurrence word-embedding similarity table directly mirroring the
LLMs Unplugged curriculum ('How AI Writes Stories', 'Context Columns', and
'Word Embeddings').
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Literal, Optional, Sequence, Tuple

import torch

from model.sampling import mask_special_logits, sample_next_token, top_k_candidates
from model.tokenizer import WholeWordTokenizer


class NGramStoryModel:
    """Count-based probabilistic story generator with 5 transparent Context Columns."""

    def __init__(
        self,
        tokenizer: WholeWordTokenizer,
        unigrams: Optional[Dict[int, int]] = None,
        bigrams: Optional[Dict[int, Dict[int, int]]] = None,
        trigrams: Optional[Dict[Tuple[int, int], Dict[int, int]]] = None,
        skip_bigrams: Optional[Dict[int, Dict[int, int]]] = None,
        cooccurrence: Optional[Dict[int, Dict[int, int]]] = None,
    ):
        self.tokenizer = tokenizer
        self.unigrams: Dict[int, int] = unigrams or {}
        self.bigrams: Dict[int, Dict[int, int]] = bigrams or {}
        self.trigrams: Dict[Tuple[int, int], Dict[int, int]] = trigrams or {}
        self.skip_bigrams: Dict[int, Dict[int, int]] = skip_bigrams or {}
        self.cooccurrence: Dict[int, Dict[int, int]] = cooccurrence or {}
        self.total_unigrams = max(1, sum(self.unigrams.values()))
        self._unigram_logits: Optional[torch.Tensor] = None
        self._unigram_logits = self._compute_logits(self.unigrams, allow_unigram_fallback=False)

    @classmethod
    def train_from_texts(
        cls,
        texts: Iterable[str],
        tokenizer: WholeWordTokenizer,
    ) -> "NGramStoryModel":
        """Tally word follower counts from an iterable of story strings."""
        unigrams: Counter[int] = Counter()
        bigrams: Dict[int, Counter[int]] = defaultdict(Counter)
        trigrams: Dict[Tuple[int, int], Counter[int]] = defaultdict(Counter)
        skip_bigrams: Dict[int, Counter[int]] = defaultdict(Counter)
        cooccurrence: Dict[int, Counter[int]] = defaultdict(Counter)

        for text in texts:
            ids = tokenizer.encode(text, add_bos=True, add_eos=False)
            if len(ids) < 2:
                continue
            for i, tok_id in enumerate(ids):
                if tokenizer.is_display_word(tok_id):
                    unigrams[tok_id] += 1
                if i >= 1:
                    bigrams[ids[i - 1]][tok_id] += 1
                if i >= 2:
                    trigrams[(ids[i - 2], ids[i - 1])][tok_id] += 1
                    skip_bigrams[ids[i - 2]][tok_id] += 1

                if tokenizer.is_display_word(tok_id):
                    for offset in (-2, -1, 1, 2):
                        j = i + offset
                        if 0 <= j < len(ids) and tokenizer.is_display_word(ids[j]):
                            cooccurrence[tok_id][ids[j]] += 1

        return cls(
            tokenizer=tokenizer,
            unigrams=dict(unigrams),
            bigrams={k: dict(v) for k, v in bigrams.items()},
            trigrams={k: dict(v) for k, v in trigrams.items()},
            skip_bigrams={k: dict(v) for k, v in skip_bigrams.items()},
            cooccurrence={k: dict(v) for k, v in cooccurrence.items()},
        )

    @classmethod
    def train_from_file(
        cls,
        corpus_path: Path,
        tokenizer: WholeWordTokenizer,
        story_separator: str = "<|endoftext|>",
        max_stories: Optional[int] = None,
    ) -> "NGramStoryModel":
        """Tally word follower counts from a story file (one story per block)."""

        def iter_stories() -> Iterable[str]:
            story_count = 0
            buffer: List[str] = []
            with corpus_path.open("r", encoding="utf-8") as f:
                for line in f:
                    stripped = line.strip()
                    if stripped == story_separator:
                        if buffer:
                            yield " ".join(buffer)
                            buffer.clear()
                            story_count += 1
                            if max_stories is not None and story_count >= max_stories:
                                break
                    elif stripped:
                        buffer.append(stripped)
                if buffer and (max_stories is None or story_count < max_stories):
                    yield " ".join(buffer)

        return cls.train_from_texts(iter_stories(), tokenizer)

    def _compute_logits(
        self,
        counts: Dict[int, int],
        smoothing: float = 0.05,
        allow_unigram_fallback: bool = True,
    ) -> torch.Tensor:
        """Convert raw tally counts into smooth log-probabilities over the vocabulary."""
        if counts is self.unigrams and self._unigram_logits is not None:
            return self._unigram_logits
        V = self.tokenizer.vocab_size
        total = sum(counts.values())
        if total == 0 and allow_unigram_fallback and self._unigram_logits is not None:
            return self._unigram_logits

        probs = torch.full((V,), smoothing / V, dtype=torch.float32)
        if total > 0:
            denom = total + smoothing
            for tok_id, cnt in counts.items():
                if 0 <= tok_id < V:
                    probs[tok_id] = (cnt + smoothing / V) / denom
        return torch.log(torch.clamp(probs, min=1e-9))

    def _counts_to_logits(self, counts: Dict[int, int], smoothing: float = 0.05) -> torch.Tensor:
        return self._compute_logits(counts, smoothing=smoothing, allow_unigram_fallback=True)

    def step(
        self,
        prompt: str,
        temperature: float = 0.8,
        top_k: int = 40,
        repetition_penalty: float = 1.2,
        muted_heads: Optional[Sequence[int]] = None,
        seed: Optional[int] = None,
        selection_mode: Literal["most_likely", "sample"] = "most_likely",
    ) -> dict:
        """Predict a word and expose five count-based context-column readouts."""
        ids = self.tokenizer.encode(prompt, add_bos=True)
        muted = set(muted_heads or ())
        tokens_text = [self.tokenizer.id_to_token[i] for i in ids]

        last_id = ids[-1]
        prev2_id = ids[-2] if len(ids) >= 2 else self.tokenizer.bos_id

        bigram_counts = self.bigrams.get(last_id, {})
        trigram_counts = self.trigrams.get((prev2_id, last_id), {})
        skip_counts = self.skip_bigrams.get(prev2_id, {})

        column_specs = [
            (
                1,
                "Head 1 (Last Word Dice)",
                self._counts_to_logits(bigram_counts),
                tokens_text[-1] if len(tokens_text) >= 1 else "<bos>",
                len(tokens_text) - 1,
            ),
            (
                2,
                "Head 2 (Two-Word Pair)",
                self._counts_to_logits(trigram_counts),
                f"{tokens_text[-2]} {tokens_text[-1]}" if len(tokens_text) >= 2 else tokens_text[-1],
                max(0, len(tokens_text) - 2),
            ),
            (
                3,
                "Head 3 (Skip-Back Clue)",
                self._counts_to_logits(skip_counts),
                tokens_text[-2] if len(tokens_text) >= 2 else "<bos>",
                max(0, len(tokens_text) - 2),
            ),
            (
                4,
                "Head 4 (Story Word Bank)",
                self._counts_to_logits(self.unigrams),
                "whole story",
                0,
            ),
        ]

        # Column 5 displays the blend of the active count-based columns.
        weights = [0.35, 0.45, 0.12, 0.08]
        combined_logits = torch.zeros(self.tokenizer.vocab_size, dtype=torch.float32)
        active_weight = 0.0
        for idx, (_, _, col_logits, _, _) in enumerate(column_specs):
            head_num = idx + 1
            if head_num not in muted:
                combined_logits += weights[idx] * col_logits
                active_weight += weights[idx]

        if active_weight > 0:
            combined_logits /= active_weight
        else:
            combined_logits = self._counts_to_logits(self.unigrams)

        column_specs.append(
            (
                5,
                "Head 5 (Blended Dice Book)",
                combined_logits,
                tokens_text[-1],
                len(tokens_text) - 1,
            )
        )

        raw_tokens = self.tokenizer.tokenize_text(prompt)
        context_tokens = raw_tokens if len(raw_tokens) == len(tokens_text) - 1 else tokens_text[1:]
        unknown_words = self.tokenizer.find_unknown_words(prompt)
        n_ctx = len(context_tokens)
        final_logits = combined_logits
        head_reports = []
        active_count = 0
        for head_num, role_name, h_logits, focus_word, focus_idx in column_specs:
            if head_num in muted:
                head_reports.append(
                    {
                        "head": head_num,
                        "name": role_name,
                        "sleeping": True,
                        "top_word": "Zzz...",
                        "probability": 0.0,
                        "looked_at_word": "sleeping",
                        "looked_at_index": -1,
                        "attention_strength": 0.0,
                        "token_attentions": [0.0] * n_ctx,
                        "top_candidates": [],
                    }
                )
                continue

            active_count += 1
            tok_attns = [0.0] * n_ctx
            if n_ctx > 0:
                if head_num in (1, 5):
                    tok_attns[-1] = 100.0 if head_num == 1 or n_ctx == 1 else 60.0
                    if head_num == 5 and n_ctx >= 2:
                        tok_attns[-2] = 40.0
                elif head_num == 2:
                    if n_ctx >= 2:
                        tok_attns[-2] = 50.0
                        tok_attns[-1] = 50.0
                    else:
                        tok_attns[-1] = 100.0
                elif head_num == 3:
                    tok_attns[max(0, n_ctx - 2)] = 100.0
                else:
                    even = round(100.0 / n_ctx, 1)
                    tok_attns = [even] * n_ctx

            clean_logits = mask_special_logits(h_logits, self.tokenizer, allow_eos=False)
            if head_num == 4:
                # Story Word Bank highlights real words rather than frequent punctuation tokens.
                for tid, tok_str in enumerate(self.tokenizer.id_to_token):
                    if not self.tokenizer.is_content_word(tok_str):
                        clean_logits[tid] = float("-inf")
            cands = top_k_candidates(clean_logits, self.tokenizer, k=3, temperature=max(temperature, 0.5))
            best = cands[0]
            head_reports.append(
                {
                    "head": head_num,
                    "name": role_name,
                    "sleeping": False,
                    "top_word": best.token,
                    "probability": round(best.probability * 100.0, 1),
                    "looked_at_word": focus_word if focus_word != "<bos>" else "start",
                    "looked_at_index": max(0, focus_idx - 1),
                    "attention_strength": 100.0,
                    "token_attentions": tok_attns,
                    "top_candidates": [
                        {"word": c.token, "probability": round(c.probability * 100.0, 1)}
                        for c in cands
                    ],
                }
            )

        # Context columns explain different count-based clues.  The actual
        # Dice Book prediction remains the full blended N-gram distribution,
        # rather than a shortlist made from each column's favourite word.
        chosen_id, chosen_word, overall_top = sample_next_token(
            final_logits,
            tokenizer=self.tokenizer,
            temperature=temperature,
            top_k=top_k,
            recent_ids=ids,
            repetition_penalty=repetition_penalty,
            seed=seed,
            selection_mode=selection_mode,
        )

        return {
            "mode": "ngram",
            "prompt": prompt,
            "chosen_word": chosen_word,
            "chosen_id": chosen_id,
            "selection_mode": selection_mode,
            "updated_story": self.tokenizer.append_token_to_story(prompt, chosen_word),
            "context_tokens": context_tokens,
            "unknown_words": unknown_words,
            "active_head_count": active_count,
            "all_heads_sleeping": active_count == 0,
            "heads": head_reports,
            "overall_top": [
                {"word": c.token, "probability": rounded_probability}
                for c in overall_top
                if (rounded_probability := round(c.probability * 100.0, 1)) > 0.0
            ],
            "layers": [],
        }

    def word_friends(self, word: str, top_k: int = 5) -> List[dict]:
        """Find semantically similar words using co-occurrence cosine similarity."""
        tok_id = self.tokenizer.token_to_id.get(word.lower().strip())
        if tok_id is None or tok_id not in self.cooccurrence:
            return []

        target_vec = self.cooccurrence[tok_id]
        target_norm = math.sqrt(sum(v * v for v in target_vec.values()))
        if target_norm == 0:
            return []

        scored: List[Tuple[float, int]] = []
        for other_id, vec in self.cooccurrence.items():
            if other_id == tok_id:
                continue
            tok_str = self.tokenizer.id_to_token[other_id]
            if not self.tokenizer.is_content_word(tok_str):
                continue
            dot = sum(cnt * vec.get(ctx, 0) for ctx, cnt in target_vec.items())
            if dot == 0:
                continue
            other_norm = math.sqrt(sum(v * v for v in vec.values()))
            if other_norm > 0:
                scored.append((dot / (target_norm * other_norm), other_id))

        scored.sort(reverse=True)
        return [
            {
                "word": self.tokenizer.id_to_token[tid],
                "similarity": round(sim * 100.0, 1),
            }
            for sim, tid in scored[:top_k]
        ]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "unigrams": {str(k): v for k, v in self.unigrams.items()},
            "bigrams": {str(k): {str(ck): cv for ck, cv in cnts.items()} for k, cnts in self.bigrams.items()},
            "trigrams": {
                f"{k[0]}:{k[1]}": {str(ck): cv for ck, cv in cnts.items()}
                for k, cnts in self.trigrams.items()
            },
            "skip_bigrams": {
                str(k): {str(ck): cv for ck, cv in cnts.items()}
                for k, cnts in self.skip_bigrams.items()
            },
            "cooccurrence": {
                str(k): {str(ck): cv for ck, cv in cnts.items()}
                for k, cnts in self.cooccurrence.items()
            },
        }
        path.write_text(json.dumps(payload), encoding="utf-8")

    @classmethod
    def load(cls, path: Path, tokenizer: WholeWordTokenizer) -> "NGramStoryModel":
        raw = json.loads(path.read_text(encoding="utf-8"))
        unigrams = {int(k): v for k, v in raw["unigrams"].items()}
        bigrams = {int(k): {int(ck): cv for ck, cv in cnts.items()} for k, cnts in raw["bigrams"].items()}
        trigrams = {
            tuple(int(p) for p in k.split(":")): {int(ck): cv for ck, cv in cnts.items()}
            for k, cnts in raw["trigrams"].items()
        }
        skip_bigrams = {
            int(k): {int(ck): cv for ck, cv in cnts.items()}
            for k, cnts in raw["skip_bigrams"].items()
        }
        cooccurrence = {
            int(k): {int(ck): cv for ck, cv in cnts.items()}
            for k, cnts in raw.get("cooccurrence", {}).items()
        }
        return cls(
            tokenizer=tokenizer,
            unigrams=unigrams,
            bigrams=bigrams,
            trigrams=trigrams,
            skip_bigrams=skip_bigrams,
            cooccurrence=cooccurrence,
        )
