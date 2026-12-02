---
title: The 5-Head Story Council
emoji: 🧠
colorFrom: indigo
colorTo: amber
sdk: docker
app_port: 7860
pinned: false
---

# The 5-Head Story Council: From-Scratch Educational LLM + TurboWarp Game

An interactive, glass-box NLP project inspired by **[LLMs Unplugged — How AI Writes Stories](https://www.llmsunplugged.org/lessons/how-ai-writes-stories/)** and built for **4th–5th standard students** using **MIT Scratch / TurboWarp Desktop** backed by a **from-scratch PyTorch 5-Head Transformer** trained on **[TinyStories](https://huggingface.co/datasets/roneneldan/TinyStories)**.

## Project Architecture

```text
NLP/
├── data/
│   └── prepare_data.py     # Streams TinyStories (200k) OR creates offline sample corpus
├── model/
│   ├── tokenizer.py        # From-scratch whole-word tokenizer (4,096 vocab, no ##subwords)
│   ├── ngram.py            # LLMs Unplugged "Dice Book" (Bigram/Trigram + Co-occurrence)
│   ├── sampling.py         # Greedy, Temperature, Top-k, and CTRL Repetition Penalty
│   ├── transformer.py      # 4-layer, 5-head GPT (~6.3M params) + Solo-Head & Value-Attn + Logit Lens
│   └── train.py            # Auto bf16 (RTX 4060) / fp16+GradScaler (Kaggle T4) training script
├── backend/
│   ├── engine.py           # Unified inference engine (Transformer + N-Gram + Neighbors + Impostor)
│   ├── server.py           # FastAPI (+ CORS + Next.js static export) with stdlib HTTP fallback
│   └── web_ui.py           # Built-in fallback HTML Story Council lab at http://127.0.0.1:8000/
├── frontend/               # Next.js + Tailwind gamified app ("Story Council Academy")
│   └── src/                # 5 Animated Detectives, Probability Spinner, Word Galaxy, Missions & Quiz
├── scratch/
│   ├── llm_blocks.js       # Custom TurboWarp Extension ("Story Council AI" blocks)
│   ├── build_sb3.py        # Generates starter StoryCouncil.sb3 (Stage + 5 Head Sprites)
│   └── StoryCouncil.sb3    # Ready-to-open Scratch 3.0 / TurboWarp project
└── tests/
    └── test_pipeline.py    # End-to-end automated verification tests
```

## Quickstart

### 1. Install dependencies (in your PyTorch environment)

```powershell
pip install -r requirements.txt
```

### 2. Option A — Instant Offline Smoke Test (1 minute)

```powershell
python -m data.prepare_data --sample-only
python -m model.train --max-steps 120 --batch-size 16 --seq-len 64 --eval-every 60
```

### 2. Option B — Full RTX 4060 Training on TinyStories (~12–15 minutes)

```powershell
python -m data.prepare_data --max-stories 200000
python -m model.train --max-steps 15000 --batch-size 48 --seq-len 256
```

> **Training on Kaggle T4 x2 instead?** Upload `data/prepare_data.py` and `model/` to a Kaggle GPU notebook and run the exact same commands—`train.py` automatically detects Turing GPUs without `bf16` and enables `fp16 + GradScaler`. Download `checkpoints/vocab.json`, `checkpoints/ngram.json`, and `checkpoints/story_llm.pt` back into `checkpoints/` locally.

### 3. Start the Local Story Council Server

```powershell
python -m backend.server --port 8000
```

- **Built-in Web Playground**: Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in any browser.
- **TurboWarp Extension URL**: `http://127.0.0.1:8000/llm_blocks.js`

### Reliable next-word selection

Normal `/step` requests use `selection_mode: "most_likely"` by default. This is a strict
contract: `chosen_word` is always the first entry in `overall_top`, so the word displayed as
most probable is the word appended to `updated_story`. Those displayed probabilities are computed
over the **full adjusted vocabulary distribution** (not renormalized over the five displayed words).
The frontend also commits the preview it shows instead of requesting a second prediction.

The weighted dice-roll demonstration is still available only when a client explicitly sends
`"selection_mode": "sample"`. This keeps classroom experiments possible without making normal
story generation unpredictable.

### What this model can and cannot show

This is a compact, from-scratch **6.3M-parameter educational Transformer**, not a general-purpose
story writer. It predicts patterns from its limited TinyStories-derived training corpus, so an output
can be awkward, biased by common training phrases, or wrong about the world. Its value in class is
that its real tokens, attention computations, model scores, head muting, and embedding vectors are
inspectable. The app labels an individual head as a *readout*, not a final vote: only the complete
model distribution selects the displayed next token. Future training runs save their validation loss
and training provenance in the checkpoint; the bundled historical checkpoint does not contain that
metadata, so the project does not claim a measured quality score for it.

### 4. Launch the Gamified Next.js App (`frontend/` — Story Council Academy)

If Node.js is not yet installed on Windows:

```powershell
winget install OpenJS.NodeJS.LTS
```

Restart your terminal, then run either **dev mode** (`http://localhost:3000`):

```powershell
cd frontend
npm install
npm run dev
```

Or **build a static bundle** so `backend.server` serves the Next.js app directly on `http://127.0.0.1:8000/`:

```powershell
cd frontend
npm install
npm run build
```

### 5. Open in TurboWarp Desktop (Scratch 3.0)

1. Generate (or open) `scratch/StoryCouncil.sb3` (`python -m scratch.build_sb3`).
2. Open **TurboWarp Desktop** → **File → Load from your computer → `scratch/StoryCouncil.sb3`**.
3. Open **Settings → Desktop Settings** and enable **"Allow extensions to access any website"**.
4. Click **Add Extension (bottom-left) → Custom Extension → URL**, paste:
   `http://127.0.0.1:8000/llm_blocks.js`
   (uncheck "Run extension without sandbox" if prompted — leave sandbox **disabled** so `Story Council AI` can call localhost).
5. Use the new **Story Council AI** blocks to connect the 5 Student Sprites (`head [1..5] top word`, `head [1..5] probability %`, `head [1..5] looked at word`, `put head [1..5] to sleep?`) and Scratch's **Text to Speech** extension for **Dramatic Reading**!

## Pedagogy & Research Alignment

| Concept | In *LLMs Unplugged* | In *The 5-Head Story Council* |
|---|---|---|
| Word probabilities | Tally tables & cups of counters | **Dice Book (N-Gram)** mode vs. the full Transformer next-word distribution |
| Attention / Context Columns | Grammar context columns | **5 Student Heads** using real **Direct Logit Attribution** + attention links |
| Head specialization | — | **Nap Time**: click a sprite to zero out that head in PyTorch live |
| Avoiding boring loops | Weighted dice rolls & temperature | Explicit dice-roll lesson for sampling, score sharpness, and No-Echo Penalty |
| Word Embeddings | Row-similarity matrix | **Word Friends** cosine similarity + 2D PCA coordinates from `tok_emb` |
| Evaluation Gap (Sec. 4) | Noted as future work | 5-question Pre/Post literacy quiz for a classroom user study |

## Suggested 5-Question Pre/Post Literacy Quiz (User Study)

1. *When an AI writes a story, does it understand feelings like a human, or predict likely next words?*
2. *If an AI always picks the single highest-scoring word (Temperature = 0), what happens to the story?*
3. *Why do we use 5 "Heads" instead of just 1?*
4. *How does the AI know that "puppy" and "kitten" are closer together than "puppy" and "bicycle"?*
5. *If we put Head 2 to sleep, does the whole story break or just change style?*
