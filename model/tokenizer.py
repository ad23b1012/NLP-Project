"""From-scratch whole-word tokenizer designed for children's stories.

Unlike subword BPE tokenizers (which split words into confusing pieces like
'play' + '##ing'), this tokenizer keeps whole readable English words and basic
punctuation as individual tokens so 4th/5th graders see clear word votes.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

SPECIAL_TOKENS: List[str] = ["<pad>", "<unk>", "<bos>", "<eos>"]
PAD_TOKEN = "<pad>"
UNK_TOKEN = "<unk>"
BOS_TOKEN = "<bos>"
EOS_TOKEN = "<eos>"

_TOKEN_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|[0-9]+|[.,!?;:\"]")
_SENTENCE_END_PUNCT = {".", "!", "?"}
_ATTACH_LEFT_PUNCT = {".", ",", "!", "?", ";", ":"}


class WholeWordTokenizer:
    """Case-folded whole-word tokenizer with smart story detokenization."""

    def __init__(self, id_to_token: Sequence[str]):
        self.id_to_token: List[str] = list(id_to_token)
        self.token_to_id: Dict[str, int] = {tok: idx for idx, tok in enumerate(self.id_to_token)}

        self.pad_id = self.token_to_id[PAD_TOKEN]
        self.unk_id = self.token_to_id[UNK_TOKEN]
        self.bos_id = self.token_to_id[BOS_TOKEN]
        self.eos_id = self.token_to_id[EOS_TOKEN]

    @property
    def vocab_size(self) -> int:
        return len(self.id_to_token)

    @staticmethod
    def tokenize_text(text: str) -> List[str]:
        """Split text into lowercase whole words and standalone punctuation."""
        return _TOKEN_RE.findall(text.lower())

    @classmethod
    def train_from_texts(
        cls,
        texts: Iterable[str],
        vocab_size: int = 4096,
        min_freq: int = 2,
    ) -> "WholeWordTokenizer":
        """Build a vocabulary of the most frequent whole words from a story corpus."""
        counts: Counter[str] = Counter()
        for text in texts:
            counts.update(cls.tokenize_text(text))

        vocab = list(SPECIAL_TOKENS)
        max_words = max(0, vocab_size - len(vocab))
        for token, freq in counts.most_common():
            if len(vocab) >= len(SPECIAL_TOKENS) + max_words:
                break
            if freq < min_freq:
                break
            if token not in SPECIAL_TOKENS:
                vocab.append(token)

        return cls(vocab)

    @classmethod
    def train_from_file(
        cls,
        corpus_path: Path,
        vocab_size: int = 4096,
        min_freq: int = 2,
        story_separator: str = "<|endoftext|>",
    ) -> "WholeWordTokenizer":
        """Train vocabulary directly by streaming a text file line-by-line."""
        counts: Counter[str] = Counter()
        with corpus_path.open("r", encoding="utf-8") as f:
            for line in f:
                stripped = line.strip()
                if not stripped or stripped == story_separator:
                    continue
                counts.update(cls.tokenize_text(stripped))

        vocab = list(SPECIAL_TOKENS)
        for token, freq in counts.most_common():
            if len(vocab) >= vocab_size:
                break
            if freq < min_freq:
                break
            if token not in SPECIAL_TOKENS:
                vocab.append(token)

        return cls(vocab)

    def encode(
        self,
        text: str,
        add_bos: bool = False,
        add_eos: bool = False,
    ) -> List[int]:
        """Convert raw text to a list of integer token IDs."""
        ids = [self.token_to_id.get(tok, self.unk_id) for tok in self.tokenize_text(text)]
        if add_bos:
            ids = [self.bos_id] + ids
        if add_eos:
            ids = ids + [self.eos_id]
        return ids

    def find_unknown_words(self, text: str) -> List[str]:
        """Return unique out-of-vocabulary words from text in order of appearance."""
        seen = set()
        unknowns: List[str] = []
        for tok in self.tokenize_text(text):
            if tok not in self.token_to_id and tok not in seen:
                seen.add(tok)
                unknowns.append(tok)
        return unknowns

    def decode(self, ids: Sequence[int], skip_special: bool = True) -> str:
        """Convert token IDs back into readable, capitalized story text."""
        tokens = []
        specials = set(SPECIAL_TOKENS)
        for idx in ids:
            if 0 <= idx < len(self.id_to_token):
                tok = self.id_to_token[idx]
            else:
                tok = UNK_TOKEN
            if skip_special and tok in specials:
                continue
            tokens.append(tok)
        return self.detokenize(tokens)

    @staticmethod
    def detokenize(tokens: Sequence[str]) -> str:
        """Join word and punctuation tokens with natural spacing and capitalization."""
        parts: List[str] = []
        capitalize_next = True
        in_quotes = False

        for tok in tokens:
            if tok == '"':
                if not in_quotes:
                    prefix = " " if parts else ""
                    parts.append(f'{prefix}"')
                    in_quotes = True
                else:
                    parts.append('"')
                    in_quotes = False
                continue

            if tok in _ATTACH_LEFT_PUNCT:
                parts.append(tok)
                if tok in _SENTENCE_END_PUNCT:
                    capitalize_next = True
                continue

            word = tok
            if capitalize_next:
                word = word.capitalize()
                capitalize_next = False
            elif word == "i":
                word = "I"

            if not parts or parts[-1].endswith('"') and in_quotes and (len(parts) == 1 or parts[-1] == ' "'):
                parts.append(word)
            else:
                parts.append(f" {word}")

        return "".join(parts).strip()

    @staticmethod
    def append_token_to_story(story: str, token: str) -> str:
        """Append a single predicted token cleanly onto an existing story string."""
        if not story:
            return WholeWordTokenizer.detokenize([token])
        existing = WholeWordTokenizer.tokenize_text(story)
        return WholeWordTokenizer.detokenize(existing + [token])

    def is_display_word(self, token_id: int) -> bool:
        """Return True if token_id is a real story token (not special padding/unk)."""
        if not (0 <= token_id < len(self.id_to_token)):
            return False
        return self.id_to_token[token_id] not in SPECIAL_TOKENS

    def is_content_word(self, token: str) -> bool:
        """Return True for alphabetic words (used in Word Friends embeddings)."""
        return token.isalpha() and token not in SPECIAL_TOKENS

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"vocab": self.id_to_token}
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "WholeWordTokenizer":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return cls(payload["vocab"])
