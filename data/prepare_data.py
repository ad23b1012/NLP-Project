"""Prepare TinyStories or a built-in children's story sample corpus.

Usage:
    # Download 200,000 TinyStories (recommended for RTX 4060 training):
    python -m data.prepare_data --max-stories 200000

    # Create a small offline sample corpus for instant smoke-testing:
    python -m data.prepare_data --sample-only
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, List

STORY_SEPARATOR = "<|endoftext|>"

SAMPLE_STORIES: List[str] = [
    "Once upon a time, a little dog named Max lived in a small blue house. Max loved to run in the green park and chase red balls. One sunny morning, Max found a shiny yellow key under a tall tree. He carried the key home to his friend Lily, and they opened a secret box full of sweet apples.",
    "One day, a small cat named Bella saw a bright butterfly in the garden. The butterfly flew over the tall fence and landed on a purple flower. Bella jumped carefully so she would not scare her new friend. They played together until the orange sun went down behind the hills.",
    "In a quiet forest, a tiny rabbit named Pip wanted to bake a big berry pie. Pip picked sweet red berries from the bushes and carried them in a wooden basket. His friend Bear helped mix the flour and honey. Soon the warm kitchen smelled wonderful, and all the forest animals shared the pie.",
    "Lily had a red kite with a long silver tail. When the wind blew across the meadow, Lily ran fast and watched the kite fly high into the blue sky. A friendly bird flew beside the kite and sang a happy song. Lily smiled and waved at the bird from the soft grass.",
    "Tom built a tall castle out of smooth brown blocks on the living room rug. His baby sister Mia crawled over and laughed when she saw the tiny flag on top. Tom gave Mia a green block so she could build a little bridge beside the castle. Together they made a whole toy village.",
    "One rainy afternoon, a little duck named Pip put on bright yellow boots and splashed in every puddle. A green frog hopped out from under a big leaf and asked to join the fun. They splashed and laughed until the rain stopped and a colorful rainbow appeared in the sky.",
    "Sam found a smooth gray rock near the clear river. When he turned the rock over, he saw a tiny silver snail sleeping in the shade. Sam gently put the rock back so the snail could stay safe and cool. He drew a picture of the snail in his notebook to show his teacher.",
    "At the edge of the village, an old baker made warm loaves of bread every morning. A little boy named Leo helped sweep the floor and carry fresh milk from the farm. As a reward, the baker gave Leo a sweet cinnamon bun shaped like a smiling star.",
    "Mia looked through her bedroom window and saw the bright full moon shining on the quiet pond. Fireflies danced over the water like tiny golden lanterns. Mia whispered goodnight to the moon, the pond, and the sleepy trees, and drifted off to dream of sailing across the stars.",
    "Ben had a blue bicycle with a loud silver bell. Every Saturday, he rode down the smooth path to visit his grandmother. She always waited on the porch with cold lemonade and a bowl of crisp green grapes. Ben told her stories about school while the breeze cooled the afternoon.",
    "A curious puppy named Toby dug a small hole behind the wooden bench. Out rolled an old leather ball that his dad had lost years ago! Toby barked happily and brought the ball to the back door. Everyone laughed and played catch in the yard until dinner time.",
    "Deep in the ocean, a little blue fish named Fin loved to explore colorful coral caves. One day, Fin met a shy turtle who had lost her shiny shell pearl. Fin searched between the swaying sea plants and found the pearl glowing softly. The grateful turtle became Fin's best friend.",
    "Anna planted three tiny brown seeds in a clay pot by the sunny kitchen window. Every morning she gave the soil a gentle splash of cool water. After a week, three bright green sprouts peeked out to greet the sun. Anna clapped her hands because her little garden was growing.",
    "On a snowy winter morning, Leo and Mia rolled three round snowballs to build a cheerful snowman. They gave the snowman a carrot nose, two dark button eyes, and a warm red scarf. When the cold wind blew, the snowman looked cozy and proud in the white yard.",
    "A young owl named Ollie stayed awake at night while the rest of the forest slept. Ollie listened to the gentle wind rustling through the tall pine trees and watched silver clouds drift past the moon. Before dawn, Ollie tucked his wings and fell fast asleep in his cozy tree hollow.",
    "Noah found a lost red mitten lying on the park bench. He asked the children near the swings if anyone had dropped a mitten. Soon a little girl ran up with cold fingers and a big smile. She thanked Noah warmly and put her cozy mitten right back on.",
]


SAMPLE_VAL_STORIES: List[str] = [
    "Once upon a time, a little dog named Max ran into the green park with his friend Lily.",
    "One sunny morning, a small cat and a tiny rabbit shared sweet red berries in the quiet forest.",
]


def write_corpus(
    stories: Iterable[str],
    out_dir: Path,
    val_count: int = 2000,
    max_stories: int = 200_000,
) -> tuple[Path, Path, int, int]:
    """Stream stories into train.txt and val.txt separated by STORY_SEPARATOR."""
    out_dir.mkdir(parents=True, exist_ok=True)
    train_path = out_dir / "train.txt"
    val_path = out_dir / "val.txt"

    train_written = 0
    val_written = 0

    with (
        train_path.open("w", encoding="utf-8") as f_train,
        val_path.open("w", encoding="utf-8") as f_val,
    ):
        for idx, text in enumerate(stories):
            if idx >= max_stories + val_count:
                break
            cleaned = " ".join(text.strip().split())
            if not cleaned:
                continue
            record = f"{cleaned}\n{STORY_SEPARATOR}\n"
            if idx < val_count:
                f_val.write(record)
                val_written += 1
            else:
                f_train.write(record)
                train_written += 1

    return train_path, val_path, train_written, val_written


def build_sample_corpus(out_dir: Path, repeat: int = 40) -> tuple[Path, Path, int, int]:
    """Create a deterministic offline sample corpus for quick testing."""
    val_stories = SAMPLE_VAL_STORIES
    train_stories = SAMPLE_STORIES * repeat
    out_dir.mkdir(parents=True, exist_ok=True)
    train_path = out_dir / "train.txt"
    val_path = out_dir / "val.txt"

    with val_path.open("w", encoding="utf-8") as f_val:
        for story in val_stories:
            f_val.write(f"{story}\n{STORY_SEPARATOR}\n")

    with train_path.open("w", encoding="utf-8") as f_train:
        for story in train_stories:
            f_train.write(f"{story}\n{STORY_SEPARATOR}\n")

    return train_path, val_path, len(train_stories), len(val_stories)


def download_tinystories(
    out_dir: Path,
    max_stories: int = 200_000,
    val_stories: int = 2_000,
) -> tuple[Path, Path, int, int]:
    """Stream roneneldan/TinyStories from Hugging Face without loading full dataset in RAM."""
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError(
            "The 'datasets' package is required to download TinyStories. "
            "Install it with `pip install datasets`, or run with `--sample-only` for offline testing."
        ) from exc

    print(f"Streaming up to {max_stories + val_stories:,} stories from roneneldan/TinyStories...")
    ds = load_dataset("roneneldan/TinyStories", split="train", streaming=True)
    stories = (row["text"] for row in ds if row.get("text"))
    return write_corpus(stories, out_dir=out_dir, val_count=val_stories, max_stories=max_stories)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare TinyStories dataset for training.")
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--max-stories", type=int, default=200_000)
    parser.add_argument("--val-stories", type=int, default=2_000)
    parser.add_argument(
        "--sample-only",
        action="store_true",
        help="Write a small built-in children's story corpus offline without downloading TinyStories.",
    )
    args = parser.parse_args()

    if args.sample_only:
        train_p, val_p, n_tr, n_va = build_sample_corpus(args.out_dir)
    else:
        train_p, val_p, n_tr, n_va = download_tinystories(
            args.out_dir, max_stories=args.max_stories, val_stories=args.val_stories
        )

    print(f"Saved {n_tr:,} training stories -> {train_p}")
    print(f"Saved {n_va:,} validation stories -> {val_p}")


if __name__ == "__main__":
    main()
