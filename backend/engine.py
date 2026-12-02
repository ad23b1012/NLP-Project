"""Unified StoryEngine bridging the 5-Head Transformer and LLMs Unplugged N-Gram."""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Literal, Optional, Sequence

import torch

from data.prepare_data import SAMPLE_STORIES
from model.ngram import NGramStoryModel
from model.tokenizer import WholeWordTokenizer
from model.transformer import StoryTransformer


class StoryEngine:
    """Loads saved artifacts and serves next-word council steps and Word Friends."""

    def __init__(
        self,
        checkpoints_dir: Path = Path("checkpoints"),
        device: Optional[torch.device] = None,
    ):
        self.checkpoints_dir = checkpoints_dir
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer: WholeWordTokenizer
        self.ngram: NGramStoryModel
        self.transformer: Optional[StoryTransformer] = None
        self.bootstrapped_sample = False

        self.reload()

    def reload(self) -> None:
        """Load tokenizer, N-gram tables, and Transformer checkpoint if available."""
        vocab_path = self.checkpoints_dir / "vocab.json"
        ngram_path = self.checkpoints_dir / "ngram.json"
        ckpt_path = self.checkpoints_dir / "story_llm.pt"

        if vocab_path.exists():
            self.tokenizer = WholeWordTokenizer.load(vocab_path)
            self.bootstrapped_sample = False
        else:
            self.tokenizer = WholeWordTokenizer.train_from_texts(
                SAMPLE_STORIES, vocab_size=1024, min_freq=1
            )
            self.bootstrapped_sample = True

        if ngram_path.exists():
            self.ngram = NGramStoryModel.load(ngram_path, self.tokenizer)
        else:
            self.ngram = self._build_in_memory_ngram(self.tokenizer)

        if ckpt_path.exists():
            ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=True)
            self.transformer = StoryTransformer.from_checkpoint(ckpt, device=self.device)
            self.transformer.eval()
        else:
            self.transformer = None

    @staticmethod
    def _build_in_memory_ngram(tokenizer: WholeWordTokenizer) -> NGramStoryModel:
        unigrams: Counter[int] = Counter()
        bigrams: Dict[int, Counter[int]] = defaultdict(Counter)
        trigrams: Dict[tuple[int, int], Counter[int]] = defaultdict(Counter)
        skip_bigrams: Dict[int, Counter[int]] = defaultdict(Counter)
        cooccurrence: Dict[int, Counter[int]] = defaultdict(Counter)

        for story in SAMPLE_STORIES:
            ids = tokenizer.encode(story, add_bos=True)
            for i, tid in enumerate(ids):
                if tokenizer.is_display_word(tid):
                    unigrams[tid] += 1
                if i >= 1:
                    bigrams[ids[i - 1]][tid] += 1
                if i >= 2:
                    trigrams[(ids[i - 2], ids[i - 1])][tid] += 1
                    skip_bigrams[ids[i - 2]][tid] += 1
                if tokenizer.is_display_word(tid):
                    for offset in (-2, -1, 1, 2):
                        j = i + offset
                        if 0 <= j < len(ids) and tokenizer.is_display_word(ids[j]):
                            cooccurrence[tid][ids[j]] += 1

        return NGramStoryModel(
            tokenizer=tokenizer,
            unigrams=dict(unigrams),
            bigrams={k: dict(v) for k, v in bigrams.items()},
            trigrams={k: dict(v) for k, v in trigrams.items()},
            skip_bigrams={k: dict(v) for k, v in skip_bigrams.items()},
            cooccurrence={k: dict(v) for k, v in cooccurrence.items()},
        )

    def health(self) -> dict:
        return {
            "status": "ok",
            "device": str(self.device),
            "vocab_size": self.tokenizer.vocab_size,
            "transformer_ready": self.transformer is not None,
            "transformer_params": (
                self.transformer.count_parameters() if self.transformer is not None else 0
            ),
            "ngram_ready": True,
            "bootstrapped_sample": self.bootstrapped_sample,
        }

    def step(
        self,
        prompt: str,
        temperature: float = 0.8,
        top_k: int = 40,
        repetition_penalty: float = 1.2,
        mode: str = "transformer",
        muted_heads: Optional[Sequence[int]] = None,
        seed: Optional[int] = None,
        selection_mode: Literal["most_likely", "sample"] = "most_likely",
    ) -> dict:
        clean_prompt = prompt.strip() or "Once upon a time"
        requested_mode = mode.lower().strip()
        if selection_mode not in {"most_likely", "sample"}:
            raise ValueError("selection_mode must be 'most_likely' or 'sample'")

        if requested_mode == "transformer" and self.transformer is not None:
            result = self.transformer.step(
                prompt=clean_prompt,
                tokenizer=self.tokenizer,
                temperature=temperature,
                top_k=top_k,
                repetition_penalty=repetition_penalty,
                muted_heads=muted_heads,
                seed=seed,
                selection_mode=selection_mode,
            )
            result["fallback_used"] = False
            self._assert_default_selection_contract(result)
            return result

        result = self.ngram.step(
            prompt=clean_prompt,
            temperature=temperature,
            top_k=top_k,
            repetition_penalty=repetition_penalty,
            muted_heads=muted_heads,
            seed=seed,
            selection_mode=selection_mode,
        )
        result["fallback_used"] = requested_mode == "transformer" and self.transformer is None
        self._assert_default_selection_contract(result)
        return result

    @staticmethod
    def _assert_default_selection_contract(result: dict) -> None:
        """Fail closed if a normal response ever disagrees with its preview."""
        if result.get("selection_mode") != "most_likely":
            return
        candidates = result.get("overall_top") or []
        if not candidates or result.get("chosen_word") != candidates[0].get("word"):
            raise RuntimeError(
                "Generation contract violated: default chosen_word must equal overall_top[0].word"
            )

    def neighbors(self, word: str, top_k: int = 5, mode: str = "auto") -> dict:
        clean_word = word.lower().strip()
        use_transformer = (
            mode in ("auto", "transformer") and self.transformer is not None
        )
        if use_transformer:
            assert self.transformer is not None
            friends = self.transformer.word_friends(clean_word, self.tokenizer, top_k=top_k)
            source = "transformer_embeddings"
        else:
            friends = self.ngram.word_friends(clean_word, top_k=top_k)
            source = "cooccurrence_embeddings"

        return {
            "word": clean_word,
            "source": source,
            "friends": friends,
        }

    def odd_one_out(self, seed_word: Optional[str] = None) -> dict:
        """Build a 4-word 'Word Impostor' puzzle from real embedding distances."""
        candidate_seeds = [
            "dog", "rabbit", "happy", "apple", "forest", "house", "sun", "king", "bird", "cake"
        ]
        available = [w for w in candidate_seeds if w in self.tokenizer.token_to_id]
        anchor = (
            seed_word.lower().strip()
            if seed_word and seed_word.lower().strip() in self.tokenizer.token_to_id
            else random.choice(available or ["dog"])
        )

        friends_data = self.neighbors(anchor, top_k=12, mode="auto")["friends"]
        cluster = [anchor]
        for item in friends_data:
            w = item["word"]
            if len(w) >= 3 and w not in cluster and not w.endswith("s"):
                cluster.append(w)
            if len(cluster) >= 3:
                break
        # Fill remaining cluster slots if needed from top neighbors regardless of suffix.
        for item in friends_data:
            if len(cluster) >= 3:
                break
            if item["word"] not in cluster:
                cluster.append(item["word"])

        # Pick an outlier from mid-frequency content words with low similarity to anchor.
        neighbor_set = {item["word"] for item in friends_data} | set(cluster)
        pool = [
            tok
            for idx, tok in enumerate(self.tokenizer.id_to_token[: min(600, self.tokenizer.vocab_size)])
            if self.tokenizer.is_content_word(tok) and len(tok) >= 4 and tok not in neighbor_set
        ]
        if self.transformer is not None and pool:
            emb = self.transformer.tok_emb.weight.detach().float().cpu()
            norms = torch.linalg.vector_norm(emb, dim=-1, keepdim=True).clamp(min=1e-8)
            emb_unit = emb / norms
            a_id = self.tokenizer.token_to_id[anchor]
            target = emb_unit[a_id]
            scored = []
            for tok in pool:
                tid = self.tokenizer.token_to_id[tok]
                sim = float((emb_unit[tid] @ target).item())
                scored.append((abs(sim), sim, tok))
            scored.sort(key=lambda x: x[0])
            outlier_pool = [t for _, _, t in scored[: min(15, len(scored))]]
            outlier = random.choice(outlier_pool)
        else:
            outlier = random.choice(pool) if pool else "spoon"

        words = cluster[:3] + [outlier]
        random.shuffle(words)
        return {
            "anchor": anchor,
            "words": words,
            "outlier": outlier,
            "cluster": cluster[:3],
            "source": "transformer_embeddings" if self.transformer is not None else "cooccurrence_embeddings",
        }

    def custom_ngram_train_and_generate(
        self,
        corpus_text: str,
        prompt: str = "",
        temperature: float = 0.8,
        repetition_penalty: float = 1.2,
        steps: int = 12,
    ) -> dict:
        """Train a fresh LLMs Unplugged N-Gram table from user sentences and generate."""
        sentences = [line.strip() for line in corpus_text.splitlines() if line.strip()]
        if not sentences:
            sentences = ["See Spot run. Spot can run fast."]

        tok = WholeWordTokenizer.train_from_texts(sentences, vocab_size=512, min_freq=1)
        model = NGramStoryModel.train_from_texts(sentences, tok)

        # Build human-readable bigram tally table sorted by word frequency.
        rows = []
        ranked_ids = sorted(model.unigrams.keys(), key=lambda i: -model.unigrams[i])
        for tid in ranked_ids[:12]:
            word = tok.id_to_token[tid]
            followers = model.bigrams.get(tid, {})
            if not followers:
                continue
            sorted_f = sorted(followers.items(), key=lambda kv: -kv[1])[:5]
            rows.append(
                {
                    "word": word,
                    "total_seen": model.unigrams[tid],
                    "followers": [
                        {"word": tok.id_to_token[fid], "count": cnt}
                        for fid, cnt in sorted_f
                        if tok.is_display_word(fid)
                    ],
                }
            )

        start = prompt.strip()
        if not start:
            first_toks = tok.tokenize_text(sentences[0])
            start = tok.detokenize(first_toks[:2]) if first_toks else "Once"

        story = start
        for _ in range(max(1, min(30, steps))):
            res = model.step(
                story,
                temperature=temperature,
                top_k=20,
                repetition_penalty=repetition_penalty,
            )
            story = res["updated_story"]

        return {
            "vocab_size": tok.vocab_size,
            "sentence_count": len(sentences),
            "tally_rows": rows,
            "prompt": start,
            "generated_story": story,
        }

    def append_word(self, story: str, word: str) -> str:
        return self.tokenizer.append_token_to_story(story, word)
