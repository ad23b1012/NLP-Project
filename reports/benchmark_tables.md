# Quantitative Evaluation Tables (250 Held-Out Validation Stories)

## 1. Whole-Word Vocabulary & Unknown-Token (`<unk>`) Rate

- **Vocabulary Size:** 4,096 whole-word tokens (no `##subword` splits)
- **Validation Tokens Evaluated:** 45,202 across 250 stories
- **Unknown (`<unk>`) Tokens:** 571 (**1.263%**)

## 2. Decoding Diversity & Anti-Repetition (24 tokens generated across 60 prompts)

| Decoding Strategy | Distinct-1 ↑ | Distinct-2 ↑ | Repeated-Word Rate ↓ | 4-Gram Loop ↓ | Sample Continuation |
|---|---:|---:|---:|---:|---|
| Greedy Robot (T=0.0, top_k=0, rep=1.0) | 0.0667 | 0.1290 | 16.18% | 0.08% | One day, a little girl named lily went to the park with her mom. They saw a big tree with a swi... |
| Temperature Only (T=0.8, full vocab, rep=1.0) | 0.1618 | 0.3899 | 14.24% | 0.16% | One day, a little girl named amy was playing in her garden. She was very excited because she ha... |
| Top-k Sampling (T=0.8, top_k=5, rep=1.0) | 0.1299 | 0.3181 | 14.51% | 0.16% | One day, a little girl named amy was playing in her garden. She was very excited because she ha... |
| Top-k Sampling (T=0.8, top_k=40, rep=1.0) | 0.1576 | 0.3775 | 14.03% | 0.16% | One day, a little girl named amy was playing in her garden. She was very excited because she ha... |
| Sampling + No-Echo (T=0.8, top_k=40, rep=1.2) | 0.1646 | 0.4101 | 10.00% | 0.00% | One day, a little girl named amy was playing in her garden. She saw something incredible. When ... |
| LLMs Unplugged Dice Book (N-Gram, T=0.8, top_k=40) | 0.1833 | 0.5406 | 14.65% | 0.00% | One day, a little girl named amy. She was a little boy was so happy and said, this is a big dog... |

## 3. Model Comparison on Exact Same Validation Tokens (80 stories)

| Model | Validation Loss ↓ | Perplexity ($e^{\text{loss}}$) ↓ |
|---|---:|---:|
| Unigram Baseline (Word Frequency Only) | 5.6658 | 288.82 |
| Bigram Baseline (1-Word Context) | 3.7831 | 43.95 |
| Trigram Baseline (2-Word Context) | 3.5547 | 34.98 |
| Blended N-Gram Dice Book (Trigram/Bigram/Skip) | 3.3507 | 28.52 |
| From-Scratch 5-Head Transformer (4L, 5H, d=320) | 1.6923 | 5.43 |

## 4. Per-Head Channel Ablation & Top-1 Prediction Flip Rate (250 prompts)

| Ablation Configuration | Validation Loss ↓ | Perplexity ↓ | $\Delta$ Val Loss | Top-1 Word Flip % |
|---|---:|---:|---:|---:|
| All 5 Head Channels Awake (Baseline) | 1.6923 | 5.43 | +0.0000 | 0.0% |
| Mute Head Channel 1 (across Layers 1–4) | 1.8309 | 6.24 | +0.1386 | 10.0% |
| Mute Head Channel 2 (across Layers 1–4) | 1.7755 | 5.90 | +0.0832 | 8.8% |
| Mute Head Channel 3 (across Layers 1–4) | 1.7628 | 5.83 | +0.0705 | 9.6% |
| Mute Head Channel 4 (across Layers 1–4) | 1.7559 | 5.79 | +0.0636 | 7.6% |
| Mute Head Channel 5 (across Layers 1–4) | 1.7762 | 5.91 | +0.0839 | 7.6% |
| Mute All 5 Head Channels (0 Attention / Blind 1-Word MLP) | 4.6279 | 102.30 | +2.9356 | 78.8% |
