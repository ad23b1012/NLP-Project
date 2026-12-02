"""End-to-end verification tests for the 5-Head Story Council project."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import torch

from backend.engine import StoryEngine
from backend.server import _read_extension_js
from backend.web_ui import WEB_PLAYGROUND_HTML
from data.prepare_data import SAMPLE_STORIES, build_sample_corpus
from model.ngram import NGramStoryModel
from model.sampling import sample_next_token
from model.tokenizer import WholeWordTokenizer
from model.transformer import StoryTransformer, StoryTransformerConfig
from scratch.build_sb3 import build_sb3


class TestStoryCouncilPipeline(unittest.TestCase):
    def test_tokenizer_whole_words_and_detokenize(self) -> None:
        tok = WholeWordTokenizer.train_from_texts(SAMPLE_STORIES, vocab_size=500, min_freq=1)
        text = "Once upon a time, a little dog ran! He was happy."
        ids = tok.encode(text, add_bos=True, add_eos=True)
        decoded = tok.decode(ids, skip_special=True)
        self.assertEqual(decoded, text)
        self.assertNotIn("##", " ".join(tok.id_to_token))

    def test_ngram_dice_book_and_head_muting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            train_txt, _, _, _ = build_sample_corpus(tmp_dir / "data", repeat=3)
            tok = WholeWordTokenizer.train_from_file(train_txt, vocab_size=500, min_freq=1)
            ngram = NGramStoryModel.train_from_file(train_txt, tok)

            res = ngram.step("Once upon a time, a little dog", temperature=0.8, seed=7)
            self.assertEqual(res["mode"], "ngram")
            self.assertEqual(len(res["heads"]), 5)
            self.assertTrue(res["chosen_word"])

            muted_res = ngram.step(
                "Once upon a time, a little dog", temperature=0.8, muted_heads=[2, 4], seed=7
            )
            self.assertTrue(muted_res["heads"][1]["sleeping"])
            self.assertEqual(muted_res["heads"][1]["top_word"], "Zzz...")
            self.assertTrue(muted_res["heads"][3]["sleeping"])
            self.assertNotEqual(res["overall_top"], muted_res["overall_top"])

            friends = ngram.word_friends("dog", top_k=3)
            self.assertIsInstance(friends, list)

    def test_transformer_sdpa_matches_explicit_and_dla(self) -> None:
        tok = WholeWordTokenizer.train_from_texts(SAMPLE_STORIES, vocab_size=300, min_freq=1)
        cfg = StoryTransformerConfig(
            vocab_size=tok.vocab_size,
            n_layers=4,
            n_heads=5,
            d_model=80,
            max_seq_len=64,
            dropout=0.0,
        )
        model = StoryTransformer(cfg)
        model.eval()

        ids = tok.encode("Once upon a time, a little dog", add_bos=True)
        idx = torch.tensor([ids], dtype=torch.long)

        with torch.no_grad():
            fast_logits, _, _ = model(idx, return_details=False)
            det_logits, _, details = model(idx, return_details=True)

        self.assertTrue(torch.allclose(fast_logits, det_logits, atol=1e-4))
        self.assertEqual(len(details["per_head_residuals"]), 5)
        self.assertEqual(len(details["layer_states"]), 4)

        step_all = model.step("Once upon a time, a little dog", tok, temperature=0.8, seed=42)
        self.assertEqual(len(step_all["heads"]), 5)
        self.assertEqual(len(step_all["layers"]), 4)
        self.assertEqual(step_all["active_head_count"], 5)
        self.assertFalse(step_all["all_heads_sleeping"])
        self.assertEqual(
            len(step_all["heads"][0]["token_attentions"]), len(step_all["context_tokens"])
        )

        # The visible winner must come from the complete final Transformer
        # distribution—not a shortlist of each head's favourite word.
        with torch.no_grad():
            full_logits, _, _ = model(idx, return_details=False)
        _, expected_word, expected_top = sample_next_token(
            full_logits[0, -1, :].float().cpu(),
            tok,
            temperature=0.8,
            top_k=40,
            recent_ids=ids,
            repetition_penalty=1.2,
            seed=42,
        )
        self.assertEqual(step_all["chosen_word"], expected_word)
        self.assertEqual(step_all["overall_top"][0]["word"], expected_top[0].token)
        solo_h1 = model.step(
            "Once upon a time, a little dog", tok, temperature=0.0, muted_heads=[2, 3, 4, 5], seed=42
        )
        self.assertEqual(solo_h1["chosen_word"], solo_h1["overall_top"][0]["word"])

        step_muted = model.step(
            "Once upon a time, a little dog", tok, temperature=0.8, muted_heads=[1, 3], seed=42
        )
        self.assertTrue(step_muted["heads"][0]["sleeping"])
        self.assertTrue(step_muted["heads"][2]["sleeping"])
        self.assertFalse(step_muted["heads"][1]["sleeping"])
        self.assertEqual(step_muted["active_head_count"], 3)

        step_all_off = model.step(
            "Once upon a time, a little dog", tok, temperature=0.8, muted_heads=[1, 2, 3, 4, 5]
        )
        self.assertTrue(step_all_off["all_heads_sleeping"])
        self.assertEqual(step_all_off["active_head_count"], 0)

        # Verify OOV tracking and >max_seq_len sliding window guard.
        oov_step = model.step("Once upon Raju saw a mango", tok, temperature=0.8)
        self.assertEqual(oov_step["unknown_words"], ["raju", "mango"])
        long_prompt = " ".join(["dog"] * 90)
        long_step = model.step(long_prompt, tok, temperature=0.8)
        self.assertEqual(len(long_step["context_tokens"]), cfg.max_seq_len - 1)

        friends = model.word_friends("dog", tok, top_k=4)
        self.assertEqual(len(friends), 4)
        self.assertIn("x", friends[0])
        self.assertIn("y", friends[0])

    def test_repetition_penalty_reduces_looping(self) -> None:
        tok = WholeWordTokenizer.train_from_texts(SAMPLE_STORIES, vocab_size=300, min_freq=1)
        logits = torch.zeros(tok.vocab_size)
        dog_id = tok.token_to_id["dog"]
        ran_id = tok.token_to_id["ran"]
        logits[dog_id] = 5.0
        logits[ran_id] = 4.5

        _, greedy_word, _ = sample_next_token(
            logits, tok, temperature=0.0, recent_ids=[dog_id], repetition_penalty=1.0
        )
        self.assertEqual(greedy_word, "dog")

        _, penalized_word, _ = sample_next_token(
            logits, tok, temperature=0.0, recent_ids=[dog_id], repetition_penalty=1.5
        )
        self.assertEqual(penalized_word, "ran")

    def test_default_generation_always_commits_displayed_top_choice(self) -> None:
        """The normal UI contract must never reroll a non-top word."""
        tok = WholeWordTokenizer.train_from_texts(SAMPLE_STORIES, vocab_size=300, min_freq=1)
        cfg = StoryTransformerConfig(
            vocab_size=tok.vocab_size,
            n_layers=4,
            n_heads=5,
            d_model=80,
            max_seq_len=64,
            dropout=0.0,
        )
        model = StoryTransformer(cfg)
        model.eval()
        prompt = "Once upon a time, a little dog"

        for seed in (1, 7, 42):
            transformer_result = model.step(prompt, tok, temperature=0.8, seed=seed)
            self.assertEqual(transformer_result["selection_mode"], "most_likely")
            self.assertEqual(
                transformer_result["chosen_word"], transformer_result["overall_top"][0]["word"]
            )
            self.assertTrue(all(c["probability"] > 0 for c in transformer_result["overall_top"]))

        ngram = NGramStoryModel.train_from_texts(SAMPLE_STORIES, tok)
        for seed in (1, 7, 42):
            ngram_result = ngram.step(prompt, temperature=0.8, seed=seed)
            self.assertEqual(ngram_result["selection_mode"], "most_likely")
            self.assertEqual(ngram_result["chosen_word"], ngram_result["overall_top"][0]["word"])
            self.assertTrue(all(c["probability"] > 0 for c in ngram_result["overall_top"]))

    def test_engine_rejects_a_broken_default_prediction_contract(self) -> None:
        class BrokenModel:
            def step(self, **_: object) -> dict:
                return {
                    "selection_mode": "most_likely",
                    "chosen_word": "wrong",
                    "overall_top": [{"word": "right", "probability": 100.0}],
                }

        engine = StoryEngine(checkpoints_dir=Path("missing"), device=torch.device("cpu"))
        engine.transformer = BrokenModel()  # type: ignore[assignment]
        with self.assertRaisesRegex(RuntimeError, "Generation contract violated"):
            engine.step("A prompt", mode="transformer")

    def test_sampling_remains_explicit_opt_in(self) -> None:
        tok = WholeWordTokenizer.train_from_texts(SAMPLE_STORIES, vocab_size=300, min_freq=1)
        logits = torch.zeros(tok.vocab_size)
        dog_id = tok.token_to_id["dog"]
        ran_id = tok.token_to_id["ran"]
        logits[dog_id] = 0.1
        logits[ran_id] = 0.0

        _, default_word, default_candidates = sample_next_token(
            logits, tok, temperature=1.0, top_k=2, seed=7
        )
        self.assertEqual(default_word, default_candidates[0].token)
        _, sampled_word, sampled_candidates = sample_next_token(
            logits, tok, temperature=1.0, top_k=2, seed=7, selection_mode="sample"
        )
        self.assertIn(sampled_word, {candidate.token for candidate in sampled_candidates})

    def test_default_top_scores_use_the_full_vocabulary_distribution(self) -> None:
        """Showing only five choices must not renormalize their probabilities to 100%."""
        tok = WholeWordTokenizer.train_from_texts(SAMPLE_STORIES, vocab_size=300, min_freq=1)
        logits = torch.zeros(tok.vocab_size)
        dog_id = tok.token_to_id["dog"]
        ran_id = tok.token_to_id["ran"]
        logits[dog_id] = 2.0
        logits[ran_id] = 1.0

        _, word_from_five, top_from_five = sample_next_token(
            logits, tok, temperature=1.0, top_k=5
        )
        _, word_from_forty, top_from_forty = sample_next_token(
            logits, tok, temperature=1.0, top_k=40
        )
        self.assertEqual(word_from_five, "dog")
        self.assertEqual(word_from_five, word_from_forty)
        self.assertEqual(top_from_five[0].token, top_from_forty[0].token)
        self.assertAlmostEqual(top_from_five[0].probability, top_from_forty[0].probability)

    def test_checkpoint_save_load_and_engine(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ckpt_dir = Path(tmp) / "checkpoints"
            ckpt_dir.mkdir()
            tok = WholeWordTokenizer.train_from_texts(SAMPLE_STORIES, vocab_size=300, min_freq=1)
            tok.save(ckpt_dir / "vocab.json")

            train_txt, _, _, _ = build_sample_corpus(Path(tmp) / "data", repeat=2)
            ngram = NGramStoryModel.train_from_file(train_txt, tok)
            ngram.save(ckpt_dir / "ngram.json")

            cfg = StoryTransformerConfig(
                vocab_size=tok.vocab_size, n_layers=4, n_heads=5, d_model=80, max_seq_len=64
            )
            model = StoryTransformer(cfg)
            torch.save(model.to_checkpoint(str(ckpt_dir / "vocab.json")), ckpt_dir / "story_llm.pt")

            engine = StoryEngine(checkpoints_dir=ckpt_dir, device=torch.device("cpu"))
            health = engine.health()
            self.assertTrue(health["transformer_ready"])
            self.assertFalse(health["bootstrapped_sample"])

            tr_step = engine.step("Once upon a time", mode="transformer", seed=1)
            self.assertEqual(tr_step["mode"], "transformer")
            self.assertFalse(tr_step["fallback_used"])

            ng_step = engine.step("Once upon a time", mode="ngram", seed=1)
            self.assertEqual(ng_step["mode"], "ngram")

            nbrs = engine.neighbors("dog", top_k=3)
            self.assertEqual(nbrs["source"], "transformer_embeddings")
            self.assertEqual(len(nbrs["friends"]), 3)

            puzzle = engine.odd_one_out("dog")
            self.assertEqual(len(puzzle["words"]), 4)
            self.assertIn(puzzle["outlier"], puzzle["words"])

    def test_http_server_routes_and_sb3_generation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            sb3_path = build_sb3(tmp_dir / "StoryCouncil.sb3")
            self.assertTrue(sb3_path.exists())
            with zipfile.ZipFile(sb3_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("project.json", names)
                proj = json.loads(zf.read("project.json"))
                self.assertEqual(len(proj["targets"]), 6)  # Stage + 5 Heads
                for target in proj["targets"]:
                    for costume in target["costumes"]:
                        self.assertIn(costume["md5ext"], names)

            # Exercise stdlib HTTP handler routes directly on an ephemeral localhost port.
            from backend.server import run_stdlib_server  # noqa: F401
            engine = StoryEngine(checkpoints_dir=tmp_dir / "missing", device=torch.device("cpu"))

            from http.server import BaseHTTPRequestHandler
            from urllib.parse import parse_qs, urlparse

            class MiniHandler(BaseHTTPRequestHandler):
                def do_GET(self) -> None:
                    parsed = urlparse(self.path)
                    if parsed.path == "/health":
                        data = json.dumps(engine.health()).encode()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(data)
                    elif parsed.path == "/neighbors":
                        word = parse_qs(parsed.query).get("word", ["dog"])[0]
                        data = json.dumps(engine.neighbors(word)).encode()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(data)
                    elif parsed.path == "/llm_blocks.js":
                        data = _read_extension_js().encode()
                        self.send_response(200)
                        self.end_headers()
                        self.wfile.write(data)
                    elif parsed.path == "/":
                        data = WEB_PLAYGROUND_HTML.encode()
                        self.send_response(200)
                        self.end_headers()
                        self.wfile.write(data)

                def do_POST(self) -> None:
                    length = int(self.headers.get("Content-Length", "0"))
                    body = json.loads(self.rfile.read(length).decode())
                    data = json.dumps(engine.step(**body)).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(data)

                def log_message(self, format: str, *args) -> None:  # noqa: A002
                    return

            try:
                httpd = ThreadingHTTPServer(("127.0.0.1", 0), MiniHandler)
            except PermissionError as exc:
                self.skipTest(f"Local socket binding is unavailable in this environment: {exc}")
            port = httpd.server_port
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            try:
                health = json.loads(
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/health").read().decode()
                )
                self.assertEqual(health["status"], "ok")

                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/step",
                    data=json.dumps({"prompt": "Once upon a time", "mode": "ngram"}).encode(),
                    headers={"Content-Type": "application/json"},
                )
                step_resp = json.loads(urllib.request.urlopen(req).read().decode())
                self.assertEqual(len(step_resp["heads"]), 5)

                ext_js = urllib.request.urlopen(f"http://127.0.0.1:{port}/llm_blocks.js").read().decode()
                self.assertIn("storyCouncilAI", ext_js)
            finally:
                httpd.shutdown()
                httpd.server_close()

    def test_fastapi_routes_if_installed(self) -> None:
        try:
            from fastapi.testclient import TestClient
            from backend.server import create_fastapi_app
        except ImportError:
            self.skipTest("fastapi not installed")

        with tempfile.TemporaryDirectory() as tmp:
            engine = StoryEngine(checkpoints_dir=Path(tmp) / "missing", device=torch.device("cpu"))
            client = TestClient(create_fastapi_app(engine))
            res = client.post(
                "/step",
                json={
                    "prompt": "Once upon a time, a little dog",
                    "temperature": 0.8,
                    "repetition_penalty": 1.2,
                    "mode": "ngram",
                    "muted_heads": [2],
                },
            )
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertEqual(len(body["heads"]), 5)
            self.assertTrue(body["heads"][1]["sleeping"])

            app_res = client.post("/append", json={"story": "The dog", "word": "."})
            self.assertEqual(app_res.status_code, 200)
            self.assertEqual(app_res.json()["updated_story"], "The dog.")

            odd_res = client.get("/odd-one-out?seed_word=dog")
            self.assertEqual(odd_res.status_code, 200)
            self.assertEqual(len(odd_res.json()["words"]), 4)

            cust_res = client.post(
                "/custom-ngram",
                json={
                    "corpus_text": "See Spot run.\nSpot can run fast.",
                    "prompt": "See Spot",
                    "steps": 6,
                },
            )
            self.assertEqual(cust_res.status_code, 200)
            self.assertTrue(len(cust_res.json()["tally_rows"]) > 0)
            self.assertTrue(cust_res.json()["generated_story"].lower().startswith("see spot"))


if __name__ == "__main__":
    unittest.main()
