# 🧠 The 5-Head Story Council

**An interactive, glass-box educational LLM and classroom workshop** inspired by [**LLMs Unplugged — How AI Writes Stories**](https://www.llmsunplugged.org/lessons/how-ai-writes-stories/), built for **4th–5th standard students** with a **from-scratch 6.33M-parameter PyTorch Transformer**, a **Next.js interactive lab (*Story Council Academy*)**, and a **TurboWarp / Scratch 3.0 extension**.

Instead of treating AI as a magic black box, students can **generate stories first**, then inspect **whole-word tokens**, **5 attention heads** (with live **Nap/Mute** ablation), **4 discussion rounds (layers)**, **word embeddings (*Word Galaxy*)**, and a **hands-on *LLMs Unplugged* 4-colour Cup & Tally Ledger workshop**.

---

## ✨ What's Inside

1. **5-Head Story Arena (Generate First)**
   - **5 Expressive Detectives (*Scout, Sprout, Sunny, Pip, Nova*)**: View each head's readable clue sentence (*"Scout looked at 'eat' and votes 'apple'"*), value-weighted attention spotlight on hover, and live **Nap** button to zero out any head channel across all 4 layers.
   - **Always #1 vs. Cup & Counters**: Compare deterministic top-1 decoding against real weighted sampling using Red, Blue, Green, and Yellow counters in a cup.
   - **4 Rounds of Discussion (Logit Lens)**: Watch the model's top guess sharpen from Layer 1 to Layer 4.
   - **Temperature & No-Echo Guard**: Experiment with *Robot (`0.0`)*, *Storyteller (`0.8`)*, and *Silly (`1.4`)* modes plus repetition penalty, with **Dramatic Reading** (text-to-speech).
2. **Dice vs. Brain Lab + *LLMs Unplugged* Classroom Workshop**
   - **3-Way Live Comparison**: Side-by-side generation from *N-Gram Dice Book* vs. *Greedy Robot* vs. *5-Head Transformer*.
   - **Interactive Tally Workshop**: Pre-tallied mini-books (*The Beach*, *The Storm*, *The Big Blue Ball*, *The Wombat*, or custom text), **Rewind & Step Walk** (solid vs. dashed token boxes + boxed punctuation), **4-Colour Tally Ledger**, **5 Student Sheets** (*"Nobody holds the model"*), **Shareback: Compare 2 Cup Runs**, and **Print A4 Ledger Sheets**.
3. **Word Galaxy**
   - 2D PCA map of learned token embeddings (`tok_emb`), cosine-similarity *Word Friends* search, and a *Word Impostor* puzzle.
4. **Missions & Pre/Post AI Literacy Study**
   - Gamified discovery badges + anonymous **Pre/Post Quiz** (5 MCQs + open-ended *"How does the computer pick the next word?"*) with CSV/JSON export for classroom pilots.
5. **TurboWarp / Scratch 3.0 Integration**
   - Custom extension ([`scratch/llm_blocks.js`](scratch/llm_blocks.js)) and starter project ([`scratch/StoryCouncil.sb3`](scratch/StoryCouncil.sb3)) with blocks for `ask 5 heads`, `shake cup & draw next word`, `head [1..5] readable sentence`, `put head [1..5] to sleep?`, `layer [1..4] top guess`, and `word friends`.

---

## 🚀 Quickstart (Local Run)

The repository already includes the pre-trained checkpoints ([`checkpoints/`](checkpoints/)) and pre-built Next.js static app ([`frontend/out/`](frontend/out/)).

### 1. Set up Python environment

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Start the server
```bash
python -m backend.server --port 8000
```
- **Story Council Academy (Web App):** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **TurboWarp Extension URL:** `http://127.0.0.1:8000/llm_blocks.js`

### Optional: Frontend Hot-Reload Dev Mode
If you want to edit the React/Next.js UI with live reload (requires Node.js 18+):
```bash
cd frontend
npm install
npm run dev      # Runs on http://localhost:3000 (talks to backend on port 8000)
```
To update the bundle served by `backend.server` on port `8000`:
```bash
cd frontend
npm run build    # Exports static bundle to frontend/out/
```

---

## 📊 Quantitative Evaluation (`250` Held-Out Validation Stories)

Reproduce all tables anytime with `python -m scripts.evaluate_report` (saved to [`reports/benchmark_tables.md`](reports/benchmark_tables.md)):

- **Vocabulary & Unknown-Token (`<unk>`) Rate:** `4,096` whole-word tokens (no `##subword` splits) — **`1.263%` `<unk>` rate** across `45,202` validation tokens.

### Model Perplexity (Exact Same `80` Validation Stories)

| Model | Validation Loss ↓ | Perplexity ↓ |
|---|---:|---:|
| Unigram Baseline (word frequency only) | 5.6658 | 288.82 |
| Bigram Baseline (1-word context) | 3.7831 | 43.95 |
| Trigram Baseline (2-word context) | 3.5547 | 34.98 |
| Blended N-Gram Dice Book | 3.3507 | 28.52 |
| **From-Scratch 5-Head Transformer (4L, 5H, d=320)** | **1.6923** | **5.43** |

### Decoding Diversity & Per-Head Ablation Highlights
- **Anti-Repetition (`60` prompts, `24` tokens):** Sampling + No-Echo (`T=0.8, top_k=40, rep=1.2`) cuts repeated-word rate from **`16.18%`** (Greedy) down to **`10.00%`** with **`0.00%`** 4-gram loops.
- **Per-Head Ablation (`250` prompts):** Muting individual Head Channels `1–5` raises perplexity from `5.43` to `5.79–6.24` and flips the top-1 prediction on **`7.6%–10.0%`** of prompts. Muting **all 5 heads** drops the model to 1-word context (`PPL = 102.30`, **`78.8%`** top-1 flips).

---

## 🗂️ Project Structure

```text
NLP-Project/
├── backend/
│   ├── engine.py            # Unified StoryEngine (Transformer + N-Gram + Neighbors + Impostor)
│   ├── server.py            # FastAPI + CORS + static Next.js export (with stdlib HTTP fallback)
│   └── web_ui.py            # Minimal fallback HTML UI if frontend/out is absent
├── checkpoints/
│   ├── story_llm.pt         # Pre-trained 6.33M-param 5-Head Transformer checkpoint
│   ├── vocab.json           # 4,096 whole-word vocabulary
│   └── ngram.json           # N-Gram Dice Book tally tables
├── data/
│   └── prepare_data.py      # Streams TinyStories (200k) or builds offline sample corpus
├── frontend/
│   ├── src/app/             # Story Council Academy main page & styles
│   ├── src/components/      # DetectiveAvatar, ProbabilityWheel, UnpluggedWorkshop, WordGalaxy, QuestMissions
│   └── out/                 # Pre-built static Next.js export served at /
├── model/
│   ├── tokenizer.py         # Whole-word tokenizer (no ##subwords)
│   ├── ngram.py             # LLMs Unplugged N-Gram Dice Book + co-occurrence
│   ├── sampling.py          # Greedy, Temperature, Top-k, CTRL repetition penalty
│   ├── transformer.py       # 4-layer, 5-head GPT + DLA + Value-Attn + Logit Lens + Head Muting
│   └── train.py             # Training script (CUDA bf16/fp16 or CPU)
├── reports/
│   └── benchmark_tables.md  # Generated quantitative NLP evaluation tables
├── scratch/
│   ├── llm_blocks.js        # TurboWarp custom extension ("Story Council AI")
│   ├── build_sb3.py         # Generates StoryCouncil.sb3 (Stage + 5 Head sprites)
│   └── StoryCouncil.sb3     # Ready-to-open Scratch 3.0 / TurboWarp project
├── scripts/
│   └── evaluate_report.py   # Runs perplexity, <unk>, decoding diversity & head ablation benchmarks
├── tests/
│   └── test_pipeline.py     # End-to-end automated verification suite (11 tests)
├── Dockerfile               # Container setup (port 7860)
└── requirements.txt
```

---

## 🧩 TurboWarp Desktop (Scratch 3.0) Setup

1. Start the local server: `python -m backend.server --port 8000`
2. Open **TurboWarp Desktop** → **File → Load from your computer → [`scratch/StoryCouncil.sb3`](scratch/StoryCouncil.sb3)**.
3. Go to **Settings → Desktop Settings** and enable **"Allow extensions to access any website"**.
4. Click **Add Extension (bottom-left) → Custom Extension → URL**, paste `http://127.0.0.1:8000/llm_blocks.js`, and leave sandbox **disabled** so Scratch can call localhost.
5. Use the **Story Council AI** blocks (`ask 5 heads`, `shake cup & draw`, `head [1..5] readable sentence`, `put head [1..5] to sleep?`) alongside Scratch's **Text to Speech** extension.

---

## 🧪 Tests & Optional Retraining

- **Run all unit & integration tests:**
  ```bash
  python -m unittest tests.test_pipeline -v
  ```
- **Quick offline training smoke test (~1 minute):**
  ```bash
  python -m data.prepare_data --sample-only
  python -m model.train --max-steps 120 --batch-size 16 --seq-len 64 --eval-every 60
  ```
- **Full TinyStories training (GPU):**
  ```bash
  python -m data.prepare_data --max-stories 200000
  python -m model.train --max-steps 15000 --batch-size 48 --seq-len 256
  ```

---

## 🎓 Pedagogy & Honest Limitations

| Concept | *LLMs Unplugged* | *The 5-Head Story Council* |
|---|---|---|
| Tokens | Word & punctuation cards | Whole-word tokens (`4,096` vocab, no `##subwords`) |
| Training | Counting word pairs in texts | Live step-by-step tally walk + 200k-story Transformer |
| Probabilities | Tally table & cup of counters | **Always #1** wheel vs. **Cup & Counters** weighted draw |
| Attention & Heads | Context columns | **5 Detectives** with value-weighted attention & DLA + live **Nap** muting |
| Layers | — | **4 Rounds of Discussion** (Logit Lens across Layers 1–4) |
| Embeddings | Word similarity rows | **Word Galaxy** 2D PCA + cosine *Word Friends* + *Impostor* game |
| Avoiding Loops | Weighted draws | Temperature slider + **No-Echo** repetition penalty |

> **Honest Limitations:** This is a compact **6.33M-parameter educational Transformer** trained only on children's stories (TinyStories). It has no factual knowledge or human understanding and can produce silly or repetitive text. Classroom metaphors (*"5 Detectives"*, *"4 Rounds"*, *"Cup of Counters"*) are analogies to help students picture the math—inside the model, predictions are matrix operations over token vectors.
