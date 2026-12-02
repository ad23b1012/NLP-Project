"""Quantitative benchmark script generating evaluation tables for the NLP project report.

Measures:
  1. Validation Tokenization & Unknown-Token (<unk>) Rate.
  2. Decoding diversity & repetition (Distinct-1, Distinct-2, Repeated-Word Rate,
     4-gram Loop Rate) across Greedy, Temperature, Top-k, Sampling + No-Echo,
     and LLMs Unplugged N-Gram.
  3. Validation Cross-Entropy Loss & Perplexity on the exact same tokens:
     Unigram, Bigram, Trigram, Blended N-Gram Dice Book, and 5-Head Transformer.
  4. Per-Head Channel Ablation (Delta val_loss, Delta Perplexity, and Top-1
     Prediction Flip Rate across 250 prompts when muting Heads 1-5).

Run:
    python -m scripts.evaluate_report
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import torch
import torch.nn.functional as F

from backend.engine import StoryEngine
from model.ngram import NGramStoryModel
from model.sampling import sample_next_token
from model.tokenizer import WholeWordTokenizer
from model.transformer import StoryTransformer


def load_val_stories(val_path: Path, limit: int = 250) -> List[str]:
    stories: List[str] = []
    buf: List[str] = []
    with val_path.open("r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if s == "<|endoftext|>":
                if buf:
                    stories.append(" ".join(buf))
                    buf.clear()
                    if len(stories) >= limit:
                        break
            elif s:
                buf.append(s)
    if buf and len(stories) < limit:
        stories.append(" ".join(buf))
    return stories


def compute_unk_rate(tokenizer: WholeWordTokenizer, val_stories: Sequence[str]) -> dict:
    total_tokens = 0
    unk_tokens = 0
    for story in val_stories:
        ids = tokenizer.encode(story, add_bos=False, add_eos=False)
        total_tokens += len(ids)
        unk_tokens += sum(1 for tid in ids if tid == tokenizer.unk_id)
    unk_pct = (unk_tokens / max(1, total_tokens)) * 100.0
    return {
        "stories": len(val_stories),
        "total_tokens": total_tokens,
        "unk_tokens": unk_tokens,
        "unk_pct": round(unk_pct, 3),
        "vocab_size": tokenizer.vocab_size,
    }


def compute_diversity_metrics(sequences: Sequence[List[int]]) -> Tuple[float, float, float, float]:
    """Compute Distinct-1, Distinct-2, Repeated-Word Rate, and 4-gram Loop Rate."""
    unigrams: List[int] = []
    bigrams: List[Tuple[int, int]] = []
    repeated_words = 0
    total_words = 0
    rep_4grams = 0
    total_4grams = 0

    for seq in sequences:
        unigrams.extend(seq)
        seen_toks = set()
        for tok_id in seq:
            total_words += 1
            if tok_id in seen_toks:
                repeated_words += 1
            else:
                seen_toks.add(tok_id)
        for i in range(len(seq) - 1):
            bigrams.append((seq[i], seq[i + 1]))
        seen_4 = set()
        for i in range(len(seq) - 3):
            g = (seq[i], seq[i + 1], seq[i + 2], seq[i + 3])
            total_4grams += 1
            if g in seen_4:
                rep_4grams += 1
            else:
                seen_4.add(g)

    dist1 = len(set(unigrams)) / max(1, len(unigrams))
    dist2 = len(set(bigrams)) / max(1, len(bigrams))
    rep_word_rate = repeated_words / max(1, total_words)
    rep4 = rep_4grams / max(1, total_4grams)
    return dist1, dist2, rep_word_rate, rep4


@torch.no_grad()
def evaluate_decoding_diversity(
    engine: StoryEngine,
    val_stories: Sequence[str],
    gen_tokens: int = 24,
) -> List[dict]:
    prompts = []
    for story in val_stories[:60]:
        toks = engine.tokenizer.tokenize_text(story)[:6]
        if len(toks) >= 4:
            prompts.append(engine.tokenizer.detokenize(toks))

    configs = [
        ("Greedy Robot (T=0.0, top_k=0, rep=1.0)", "transformer", 0.0, 0, 1.0, "most_likely"),
        ("Temperature Only (T=0.8, full vocab, rep=1.0)", "transformer", 0.8, 0, 1.0, "sample"),
        ("Top-k Sampling (T=0.8, top_k=5, rep=1.0)", "transformer", 0.8, 5, 1.0, "sample"),
        ("Top-k Sampling (T=0.8, top_k=40, rep=1.0)", "transformer", 0.8, 40, 1.0, "sample"),
        ("Sampling + No-Echo (T=0.8, top_k=40, rep=1.2)", "transformer", 0.8, 40, 1.2, "sample"),
        ("LLMs Unplugged Dice Book (N-Gram, T=0.8, top_k=40)", "ngram", 0.8, 40, 1.2, "sample"),
    ]

    results = []
    assert engine.transformer is not None
    model = engine.transformer
    model.eval()
    tok = engine.tokenizer
    ngram = engine.ngram

    for label, mode, temp, top_k, pen, sel_mode in configs:
        all_gen_ids: List[List[int]] = []
        sample_out = ""
        for p_idx, prompt in enumerate(prompts):
            ids = tok.encode(prompt, add_bos=True)
            gen_ids: List[int] = []
            for step_i in range(gen_tokens):
                if mode == "transformer":
                    ctx = ids[-model.config.max_seq_len :]
                    x = torch.tensor([ctx], dtype=torch.long, device=engine.device)
                    logits_t, _, _ = model(x, return_details=False)
                    next_logits = logits_t[0, -1, :].float().cpu()
                else:
                    last_id = ids[-1]
                    prev2_id = ids[-2] if len(ids) >= 2 else tok.bos_id
                    next_logits = (
                        0.35 * ngram._counts_to_logits(ngram.bigrams.get(last_id, {}))
                        + 0.45 * ngram._counts_to_logits(ngram.trigrams.get((prev2_id, last_id), {}))
                        + 0.12 * ngram._counts_to_logits(ngram.skip_bigrams.get(prev2_id, {}))
                        + 0.08 * ngram._counts_to_logits(ngram.unigrams)
                    )

                chosen_id, _, _ = sample_next_token(
                    next_logits,
                    tokenizer=tok,
                    temperature=temp,
                    top_k=top_k,
                    recent_ids=ids,
                    repetition_penalty=pen,
                    seed=1000 + p_idx * 100 + step_i,
                    selection_mode=sel_mode,  # type: ignore[arg-type]
                )
                ids.append(chosen_id)
                gen_ids.append(chosen_id)
            all_gen_ids.append(gen_ids)
            if p_idx == 0:
                sample_out = tok.decode(ids, skip_special=True)

        d1, d2, rep_word, rep4 = compute_diversity_metrics(all_gen_ids)
        results.append(
            {
                "label": label,
                "distinct_1": round(d1, 4),
                "distinct_2": round(d2, 4),
                "rep_word_pct": round(rep_word * 100.0, 2),
                "rep_4gram_pct": round(rep4 * 100.0, 2),
                "sample": sample_out,
            }
        )
    return results


@torch.no_grad()
def evaluate_transformer_val_loss(
    model: StoryTransformer,
    tokenizer: WholeWordTokenizer,
    val_stories: Sequence[str],
    device: torch.device,
    muted_heads: Sequence[int] = (),
    seq_len: int = 128,
) -> float:
    model.eval()
    muted_0 = [h - 1 for h in muted_heads]
    total_loss = 0.0
    total_tokens = 0

    for story in val_stories:
        ids = tokenizer.encode(story, add_bos=True, add_eos=True)
        if len(ids) < 8:
            continue
        ids = ids[: seq_len + 1]
        x = torch.tensor([ids[:-1]], dtype=torch.long, device=device)
        y = torch.tensor([ids[1:]], dtype=torch.long, device=device)
        logits, _, _ = model(
            x,
            return_details=False,
            muted_head_indices=muted_0 if muted_0 else None,
        )
        loss_sum = F.cross_entropy(logits.view(-1, logits.size(-1)), y.view(-1), reduction="sum")
        total_loss += float(loss_sum.item())
        total_tokens += y.numel()

    return total_loss / max(1, total_tokens)


def evaluate_ngram_baselines_val_loss(
    ngram: NGramStoryModel,
    tokenizer: WholeWordTokenizer,
    val_stories: Sequence[str],
    seq_len: int = 128,
) -> Dict[str, float]:
    """Evaluate Unigram, Bigram, Trigram, and Blended N-Gram on exact same tokens."""
    uni_logits = ngram._counts_to_logits(ngram.unigrams)
    uni_log_probs = F.log_softmax(uni_logits, dim=-1)

    bi_cache: Dict[int, torch.Tensor] = {}
    tri_cache: Dict[Tuple[int, int], torch.Tensor] = {}
    skip_cache: Dict[int, torch.Tensor] = {}

    uni_nll = 0.0
    bi_nll = 0.0
    tri_nll = 0.0
    blended_nll = 0.0
    total_tokens = 0

    for story in val_stories:
        ids = tokenizer.encode(story, add_bos=True, add_eos=True)
        if len(ids) < 8:
            continue
        ids = ids[: seq_len + 1]
        for i in range(1, len(ids)):
            target_id = ids[i]
            last_id = ids[i - 1]
            prev2_id = ids[i - 2] if i >= 2 else tokenizer.bos_id

            if last_id not in bi_cache:
                bi_cache[last_id] = ngram._counts_to_logits(ngram.bigrams.get(last_id, {}))
            if (prev2_id, last_id) not in tri_cache:
                tri_cache[(prev2_id, last_id)] = ngram._counts_to_logits(
                    ngram.trigrams.get((prev2_id, last_id), {})
                )
            if prev2_id not in skip_cache:
                skip_cache[prev2_id] = ngram._counts_to_logits(ngram.skip_bigrams.get(prev2_id, {}))

            bi_lp = F.log_softmax(bi_cache[last_id], dim=-1)
            tri_lp = F.log_softmax(tri_cache[(prev2_id, last_id)], dim=-1)
            blended = (
                0.35 * bi_cache[last_id]
                + 0.45 * tri_cache[(prev2_id, last_id)]
                + 0.12 * skip_cache[prev2_id]
                + 0.08 * uni_logits
            )
            blended_lp = F.log_softmax(blended, dim=-1)

            uni_nll -= float(uni_log_probs[target_id].item())
            bi_nll -= float(bi_lp[target_id].item())
            tri_nll -= float(tri_lp[target_id].item())
            blended_nll -= float(blended_lp[target_id].item())
            total_tokens += 1

    denom = max(1, total_tokens)
    return {
        "unigram": uni_nll / denom,
        "bigram": bi_nll / denom,
        "trigram": tri_nll / denom,
        "blended": blended_nll / denom,
    }


@torch.no_grad()
def evaluate_head_flip_rates(
    model: StoryTransformer,
    tokenizer: WholeWordTokenizer,
    val_stories: Sequence[str],
    device: torch.device,
    max_prompts: int = 250,
) -> Dict[str, float]:
    """Measure how often muting each head channel changes the model's top-1 word."""
    model.eval()
    prompt_ids_list: List[List[int]] = []
    for story in val_stories:
        ids = tokenizer.encode(story, add_bos=True, add_eos=False)
        if len(ids) >= 10:
            cut = min(len(ids) - 1, 14)
            prompt_ids_list.append(ids[:cut])
        if len(prompt_ids_list) >= max_prompts:
            break

    base_top: List[int] = []
    for ids in prompt_ids_list:
        x = torch.tensor([ids], dtype=torch.long, device=device)
        logits, _, _ = model(x, return_details=False)
        base_top.append(int(torch.argmax(logits[0, -1, :]).item()))

    flip_rates: Dict[str, float] = {}
    configs: List[Tuple[str, Sequence[int]]] = [(f"head_{h}", [h]) for h in range(1, 6)] + [
        ("all_heads", [1, 2, 3, 4, 5])
    ]
    for key, muted in configs:
        muted_0 = [h - 1 for h in muted]
        flips = 0
        for idx, ids in enumerate(prompt_ids_list):
            x = torch.tensor([ids], dtype=torch.long, device=device)
            logits, _, _ = model(x, return_details=False, muted_head_indices=muted_0)
            top_id = int(torch.argmax(logits[0, -1, :]).item())
            if top_id != base_top[idx]:
                flips += 1
        flip_rates[key] = (flips / max(1, len(prompt_ids_list))) * 100.0
    flip_rates["num_prompts"] = float(len(prompt_ids_list))
    return flip_rates


def main() -> None:
    parser = argparse.ArgumentParser(description="Run report benchmarks on trained Story Council models.")
    parser.add_argument("--val-path", type=Path, default=Path("data/processed/val.txt"))
    parser.add_argument("--checkpoints-dir", type=Path, default=Path("checkpoints"))
    parser.add_argument("--num-stories", type=int, default=250)
    parser.add_argument("--loss-stories", type=int, default=80)
    parser.add_argument("--out-md", type=Path, default=Path("reports/benchmark_tables.md"))
    args = parser.parse_args()

    engine = StoryEngine(checkpoints_dir=args.checkpoints_dir)
    if engine.transformer is None:
        raise RuntimeError("Trained checkpoints/story_llm.pt is required to run benchmarks.")

    val_stories = load_val_stories(args.val_path, limit=args.num_stories)
    loss_stories = val_stories[: min(args.loss_stories, len(val_stories))]
    print(f"Loaded {len(val_stories)} validation stories for evaluation...", flush=True)

    print("[1/4] Evaluating vocabulary coverage & <unk> token rate...", flush=True)
    unk_stats = compute_unk_rate(engine.tokenizer, val_stories)

    print("[2/4] Evaluating decoding diversity (Greedy / Temp / Top-k / No-Echo)...", flush=True)
    diversity_rows = evaluate_decoding_diversity(engine, val_stories)

    print("[3/4] Evaluating Unigram, Bigram, Trigram, Blended N-Gram & Transformer PPL...", flush=True)
    ngram_losses = evaluate_ngram_baselines_val_loss(engine.ngram, engine.tokenizer, loss_stories)
    base_loss = evaluate_transformer_val_loss(
        engine.transformer, engine.tokenizer, loss_stories, engine.device, muted_heads=()
    )

    print("[4/4] Evaluating per-head ablations & 250-prompt top-word flip rates...", flush=True)
    flip_rates = evaluate_head_flip_rates(
        engine.transformer, engine.tokenizer, val_stories, engine.device, max_prompts=250
    )

    ablation_rows = [
        {
            "config": "All 5 Head Channels Awake (Baseline)",
            "val_loss": base_loss,
            "ppl": math.exp(base_loss),
            "delta_loss": 0.0,
            "flip_pct": 0.0,
        }
    ]
    for h in range(1, 6):
        h_loss = evaluate_transformer_val_loss(
            engine.transformer, engine.tokenizer, loss_stories, engine.device, muted_heads=[h]
        )
        ablation_rows.append(
            {
                "config": f"Mute Head Channel {h} (across Layers 1–4)",
                "val_loss": h_loss,
                "ppl": math.exp(h_loss),
                "delta_loss": h_loss - base_loss,
                "flip_pct": flip_rates[f"head_{h}"],
            }
        )
    all_muted_loss = evaluate_transformer_val_loss(
        engine.transformer,
        engine.tokenizer,
        loss_stories,
        engine.device,
        muted_heads=[1, 2, 3, 4, 5],
    )
    ablation_rows.append(
        {
            "config": "Mute All 5 Head Channels (0 Attention / Blind 1-Word MLP)",
            "val_loss": all_muted_loss,
            "ppl": math.exp(all_muted_loss),
            "delta_loss": all_muted_loss - base_loss,
            "flip_pct": flip_rates["all_heads"],
        }
    )

    lines = [
        f"# Quantitative Evaluation Tables ({len(val_stories)} Held-Out Validation Stories)",
        "",
        "## 1. Whole-Word Vocabulary & Unknown-Token (`<unk>`) Rate",
        "",
        f"- **Vocabulary Size:** {unk_stats['vocab_size']:,} whole-word tokens (no `##subword` splits)",
        f"- **Validation Tokens Evaluated:** {unk_stats['total_tokens']:,} across {unk_stats['stories']} stories",
        f"- **Unknown (`<unk>`) Tokens:** {unk_stats['unk_tokens']:,} (**{unk_stats['unk_pct']:.3f}%**)",
        "",
        "## 2. Decoding Diversity & Anti-Repetition (24 tokens generated across 60 prompts)",
        "",
        "| Decoding Strategy | Distinct-1 ↑ | Distinct-2 ↑ | Repeated-Word Rate ↓ | 4-Gram Loop ↓ | Sample Continuation |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for r in diversity_rows:
        sample_clean = r["sample"].replace("|", "/")[:95]
        lines.append(
            f"| {r['label']} | {r['distinct_1']:.4f} | {r['distinct_2']:.4f} | {r['rep_word_pct']:.2f}% | {r['rep_4gram_pct']:.2f}% | {sample_clean}... |"
        )

    lines.extend(
        [
            "",
            f"## 3. Model Comparison on Exact Same Validation Tokens ({len(loss_stories)} stories)",
            "",
            "| Model | Validation Loss ↓ | Perplexity ($e^{\\text{loss}}$) ↓ |",
            "|---|---:|---:|",
            f"| Unigram Baseline (Word Frequency Only) | {ngram_losses['unigram']:.4f} | {math.exp(ngram_losses['unigram']):.2f} |",
            f"| Bigram Baseline (1-Word Context) | {ngram_losses['bigram']:.4f} | {math.exp(ngram_losses['bigram']):.2f} |",
            f"| Trigram Baseline (2-Word Context) | {ngram_losses['trigram']:.4f} | {math.exp(ngram_losses['trigram']):.2f} |",
            f"| Blended N-Gram Dice Book (Trigram/Bigram/Skip) | {ngram_losses['blended']:.4f} | {math.exp(ngram_losses['blended']):.2f} |",
            f"| From-Scratch 5-Head Transformer (4L, 5H, d=320) | {base_loss:.4f} | {math.exp(base_loss):.2f} |",
            "",
            f"## 4. Per-Head Channel Ablation & Top-1 Prediction Flip Rate ({int(flip_rates['num_prompts'])} prompts)",
            "",
            "| Ablation Configuration | Validation Loss ↓ | Perplexity ↓ | $\\Delta$ Val Loss | Top-1 Word Flip % |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for r in ablation_rows:
        lines.append(
            f"| {r['config']} | {r['val_loss']:.4f} | {r['ppl']:.2f} | +{r['delta_loss']:.4f} | {r['flip_pct']:.1f}% |"
        )

    report = "\n".join(lines) + "\n"
    args.out_md.parent.mkdir(parents=True, exist_ok=True)
    args.out_md.write_text(report, encoding="utf-8")
    print("\n" + report)
    print(f"Saved report -> {args.out_md}")


if __name__ == "__main__":
    main()
