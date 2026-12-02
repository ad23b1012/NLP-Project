"""Training script for the 5-Head Story Transformer + LLMs Unplugged N-Gram model.

Auto-detects RTX 4060 (native bfloat16) vs. older GPUs like Kaggle T4 (fp16 + GradScaler)
vs. CPU fallback, and saves:
  - checkpoints/vocab.json
  - checkpoints/ngram.json
  - checkpoints/story_llm.pt

Quick offline smoke test:
    python -m data.prepare_data --sample-only
    python -m model.train --max-steps 80 --batch-size 16 --seq-len 64

Full RTX 4060 200k TinyStories run (~1.5-2.5 hours):
    python -m data.prepare_data --max-stories 200000
    python -m model.train --max-steps 15000 --batch-size 48 --seq-len 256
"""

from __future__ import annotations

import argparse
import math
import time
from pathlib import Path
from typing import Tuple

import numpy as np
import torch

from model.ngram import NGramStoryModel
from model.tokenizer import WholeWordTokenizer
from model.transformer import StoryTransformer, StoryTransformerConfig

STORY_SEPARATOR = "<|endoftext|>"


def encode_corpus_to_memmap(
    txt_path: Path,
    bin_path: Path,
    tokenizer: WholeWordTokenizer,
) -> int:
    """Stream text stories into a flat uint16 binary token file."""
    bin_path.parent.mkdir(parents=True, exist_ok=True)
    all_ids: list[int] = []
    buffer: list[str] = []

    with txt_path.open("r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped == STORY_SEPARATOR:
                if buffer:
                    all_ids.extend(tokenizer.encode(" ".join(buffer), add_bos=True, add_eos=True))
                    buffer.clear()
            elif stripped:
                buffer.append(stripped)
        if buffer:
            all_ids.extend(tokenizer.encode(" ".join(buffer), add_bos=True, add_eos=True))

    arr = np.array(all_ids, dtype=np.uint16)
    arr.tofile(bin_path)
    return len(arr)


def get_batch(
    memmap_arr: np.memmap,
    batch_size: int,
    seq_len: int,
    device: torch.device,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Sample a random batch of (input, next-token target) sequences."""
    max_start = len(memmap_arr) - seq_len - 1
    if max_start <= 0:
        raise ValueError(
            f"Corpus has {len(memmap_arr)} tokens, which is too small for seq_len={seq_len}."
        )
    starts = torch.randint(0, max_start, (batch_size,))
    x = torch.stack([torch.from_numpy(memmap_arr[s : s + seq_len].astype(np.int64)) for s in starts])
    y = torch.stack(
        [torch.from_numpy(memmap_arr[s + 1 : s + 1 + seq_len].astype(np.int64)) for s in starts]
    )
    return x.to(device, non_blocking=True), y.to(device, non_blocking=True)


def detect_precision(device: torch.device) -> Tuple[torch.dtype, bool]:
    """Choose bf16 on RTX 4060 (Ada/Ampere+) or fp16+GradScaler on T4/Turing."""
    if device.type != "cuda":
        return torch.float32, False
    if torch.cuda.is_bf16_supported():
        return torch.bfloat16, False
    return torch.float16, True


def get_lr(step: int, warmup_steps: int, max_steps: int, max_lr: float, min_lr: float) -> float:
    if step < warmup_steps:
        return max_lr * (step + 1) / max(1, warmup_steps)
    if step >= max_steps:
        return min_lr
    progress = (step - warmup_steps) / max(1, max_steps - warmup_steps)
    coeff = 0.5 * (1.0 + math.cos(math.pi * progress))
    return min_lr + coeff * (max_lr - min_lr)


@torch.no_grad()
def evaluate_loss(
    model: StoryTransformer,
    val_data: np.memmap,
    batch_size: int,
    seq_len: int,
    device: torch.device,
    amp_dtype: torch.dtype,
    eval_batches: int = 20,
) -> float:
    model.eval()
    losses = []
    for _ in range(eval_batches):
        xb, yb = get_batch(val_data, batch_size, seq_len, device)
        with torch.amp.autocast(device_type=device.type, dtype=amp_dtype, enabled=device.type == "cuda"):
            _, loss, _ = model(xb, targets=yb)
        losses.append(float(loss.item()))
    model.train()
    return sum(losses) / max(1, len(losses))


def train(args: argparse.Namespace) -> None:
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() and not args.cpu else "cpu")
    amp_dtype, use_scaler = detect_precision(device)
    print(f"Training device: {device} | autocast dtype: {amp_dtype} | scaler: {use_scaler}")

    train_txt = args.data_dir / "train.txt"
    val_txt = args.data_dir / "val.txt"
    if not train_txt.exists() or not val_txt.exists():
        raise FileNotFoundError(
            f"Missing {train_txt} or {val_txt}. Run `python -m data.prepare_data` first."
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    vocab_path = args.out_dir / "vocab.json"
    ngram_path = args.out_dir / "ngram.json"
    ckpt_path = args.out_dir / "story_llm.pt"

    print("1/4 Building whole-word vocabulary...")
    tokenizer = WholeWordTokenizer.train_from_file(
        train_txt, vocab_size=args.vocab_size, min_freq=args.min_freq
    )
    tokenizer.save(vocab_path)
    print(f"    Saved vocab ({tokenizer.vocab_size} tokens) -> {vocab_path}")

    print("2/4 Building LLMs Unplugged N-Gram Dice Book...")
    ngram = NGramStoryModel.train_from_file(
        train_txt, tokenizer, max_stories=args.ngram_max_stories
    )
    ngram.save(ngram_path)
    print(f"    Saved N-gram tables -> {ngram_path}")

    print("3/4 Tokenizing corpus into binary arrays...")
    train_bin = args.data_dir / "train.bin"
    val_bin = args.data_dir / "val.bin"
    n_train_tokens = encode_corpus_to_memmap(train_txt, train_bin, tokenizer)
    n_val_tokens = encode_corpus_to_memmap(val_txt, val_bin, tokenizer)
    print(f"    Train tokens: {n_train_tokens:,} | Val tokens: {n_val_tokens:,}")

    train_mm = np.memmap(train_bin, dtype=np.uint16, mode="r")
    val_mm = np.memmap(val_bin, dtype=np.uint16, mode="r")

    eff_seq_len = min(args.seq_len, max(16, min(len(train_mm), len(val_mm)) - 2))
    config = StoryTransformerConfig(
        vocab_size=tokenizer.vocab_size,
        n_layers=args.n_layers,
        n_heads=5,
        d_model=args.d_model,
        max_seq_len=max(eff_seq_len, args.seq_len),
        dropout=args.dropout,
    )
    model = StoryTransformer(config).to(device)
    print(f"4/4 Initialized 5-Head StoryTransformer ({model.count_parameters():,} parameters)")

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=args.lr,
        betas=(0.9, 0.95),
        weight_decay=0.1,
    )
    scaler = torch.amp.GradScaler("cuda", enabled=use_scaler)

    best_val = float("inf")
    t0 = time.time()
    model.train()

    for step in range(1, args.max_steps + 1):
        lr = get_lr(step - 1, args.warmup_steps, args.max_steps, args.lr, args.lr * 0.1)
        for group in optimizer.param_groups:
            group["lr"] = lr

        xb, yb = get_batch(train_mm, args.batch_size, eff_seq_len, device)
        optimizer.zero_grad(set_to_none=True)

        with torch.amp.autocast(device_type=device.type, dtype=amp_dtype, enabled=device.type == "cuda"):
            _, loss, _ = model(xb, targets=yb)

        if use_scaler:
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

        if step % args.log_every == 0 or step == 1 or step == args.max_steps:
            elapsed = time.time() - t0
            print(f"step {step:5d}/{args.max_steps} | loss {loss.item():.4f} | lr {lr:.2e} | {elapsed:.1f}s")

        if step % args.eval_every == 0 or step == args.max_steps:
            val_loss = evaluate_loss(model, val_mm, args.batch_size, eff_seq_len, device, amp_dtype)
            print(f"  [eval] step {step} | val_loss {val_loss:.4f}")
            if val_loss <= best_val:
                best_val = val_loss
                checkpoint = model.to_checkpoint(str(vocab_path))
                # Preserve enough provenance to report what a future checkpoint
                # actually achieved, instead of inferring quality from a demo.
                checkpoint["training_metadata"] = {
                    "step": step,
                    "validation_loss": best_val,
                    "train_tokens": n_train_tokens,
                    "validation_tokens": n_val_tokens,
                    "seed": args.seed,
                    "source": "TinyStories-prepared corpus",
                }
                torch.save(checkpoint, ckpt_path)
                print(f"  [saved] best checkpoint -> {ckpt_path}")

    # Quick story generation check after training
    sample_prompt = "Once upon a time, a little dog"
    story = sample_prompt
    for _ in range(12):
        step_out = model.step(story, tokenizer, temperature=0.8, repetition_penalty=1.2)
        story = step_out["updated_story"]
    print(f"\nSample story after training:\n  {story}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the from-scratch 5-Head Story Transformer.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--out-dir", type=Path, default=Path("checkpoints"))
    parser.add_argument("--vocab-size", type=int, default=4096)
    parser.add_argument("--min-freq", type=int, default=2)
    parser.add_argument("--n-layers", type=int, default=4)
    parser.add_argument("--d-model", type=int, default=320)
    parser.add_argument("--seq-len", type=int, default=256)
    parser.add_argument("--batch-size", type=int, default=48)
    parser.add_argument("--max-steps", type=int, default=15000)
    parser.add_argument("--warmup-steps", type=int, default=400)
    parser.add_argument("--lr", type=float, default=6e-4)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--log-every", type=int, default=100)
    parser.add_argument("--eval-every", type=int, default=500)
    parser.add_argument("--ngram-max-stories", type=int, default=50000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    train(args)


if __name__ == "__main__":
    main()
