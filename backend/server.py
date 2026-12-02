"""Local HTTP/FastAPI server exposing the 5-Head Story Council to TurboWarp Desktop.

Run:
    python -m backend.server --port 8000
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import List, Literal, Optional
from urllib.parse import parse_qs, urlparse

from backend.engine import StoryEngine
from backend.web_ui import WEB_PLAYGROUND_HTML

try:
    from pydantic import BaseModel, Field
except ImportError:  # pragma: no cover - optional when running stdlib fallback
    BaseModel = object  # type: ignore[assignment,misc]

    def Field(default_factory=list):  # type: ignore[no-redef]
        return default_factory()


class StepRequest(BaseModel):
    prompt: str = "Once upon a time, a little dog"
    temperature: float = 0.8
    top_k: int = 40
    repetition_penalty: float = 1.2
    mode: str = "transformer"
    muted_heads: List[int] = Field(default_factory=list)
    seed: Optional[int] = None
    selection_mode: Literal["most_likely", "sample"] = "most_likely"


class AppendRequest(BaseModel):
    story: str
    word: str


class CustomNgramRequest(BaseModel):
    corpus_text: str
    prompt: str = ""
    temperature: float = 0.8
    repetition_penalty: float = 1.2
    steps: int = 12


SCRATCH_EXT_PATH = Path(__file__).resolve().parent.parent / "scratch" / "llm_blocks.js"
FRONTEND_OUT_DIR = Path(__file__).resolve().parent.parent / "frontend" / "out"


def _read_extension_js() -> str:
    if SCRATCH_EXT_PATH.exists():
        return SCRATCH_EXT_PATH.read_text(encoding="utf-8")
    return "// scratch/llm_blocks.js not found"


def create_fastapi_app(engine: StoryEngine):
    """Build a FastAPI application with open CORS for TurboWarp Desktop."""
    from fastapi import FastAPI, Query
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import HTMLResponse, PlainTextResponse
    from fastapi.staticfiles import StaticFiles

    app = FastAPI(title="5-Head Story Council API", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    has_next_export = (FRONTEND_OUT_DIR / "index.html").exists()

    if not has_next_export:
        @app.get("/", response_class=HTMLResponse)
        def index():
            return WEB_PLAYGROUND_HTML

    @app.get("/health")
    def health():
        return engine.health()

    @app.post("/step")
    def step(req: StepRequest):
        return engine.step(
            prompt=req.prompt,
            temperature=req.temperature,
            top_k=req.top_k,
            repetition_penalty=req.repetition_penalty,
            mode=req.mode,
            muted_heads=req.muted_heads,
            seed=req.seed,
            selection_mode=req.selection_mode,
        )

    @app.get("/neighbors")
    def neighbors(
        word: str = Query(..., min_length=1),
        top_k: int = Query(5, ge=1, le=20),
        mode: str = Query("auto"),
    ):
        return engine.neighbors(word=word, top_k=top_k, mode=mode)

    @app.get("/odd-one-out")
    def odd_one_out(seed_word: Optional[str] = Query(None)):
        return engine.odd_one_out(seed_word=seed_word)

    @app.post("/append")
    def append_word(req: AppendRequest):
        return {"updated_story": engine.append_word(req.story, req.word)}

    @app.post("/custom-ngram")
    def custom_ngram(req: CustomNgramRequest):
        return engine.custom_ngram_train_and_generate(
            corpus_text=req.corpus_text,
            prompt=req.prompt,
            temperature=req.temperature,
            repetition_penalty=req.repetition_penalty,
            steps=req.steps,
        )

    @app.get("/llm_blocks.js")
    def extension_js():
        return PlainTextResponse(_read_extension_js(), media_type="application/javascript")

    if has_next_export:
        app.mount("/", StaticFiles(directory=str(FRONTEND_OUT_DIR), html=True), name="frontend")

    return app


def run_stdlib_server(engine: StoryEngine, host: str, port: int) -> None:
    """Zero-dependency fallback HTTP server when FastAPI/Uvicorn is not installed."""

    class Handler(BaseHTTPRequestHandler):
        def _send_cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self._send_cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self._send_cors()
            self.end_headers()

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/":
                body = WEB_PLAYGROUND_HTML.encode("utf-8")
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif parsed.path == "/health":
                self._send_json(200, engine.health())
            elif parsed.path == "/neighbors":
                qs = parse_qs(parsed.query)
                word = qs.get("word", [""])[0]
                top_k = int(qs.get("top_k", ["5"])[0])
                mode = qs.get("mode", ["auto"])[0]
                self._send_json(200, engine.neighbors(word=word, top_k=top_k, mode=mode))
            elif parsed.path == "/odd-one-out":
                qs = parse_qs(parsed.query)
                seed_word = qs.get("seed_word", [None])[0]
                self._send_json(200, engine.odd_one_out(seed_word=seed_word))
            elif parsed.path == "/llm_blocks.js":
                body = _read_extension_js().encode("utf-8")
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            data = json.loads(raw.decode("utf-8"))
            if self.path == "/step":
                result = engine.step(
                    prompt=data.get("prompt", "Once upon a time, a little dog"),
                    temperature=float(data.get("temperature", 0.8)),
                    top_k=int(data.get("top_k", 40)),
                    repetition_penalty=float(data.get("repetition_penalty", 1.2)),
                    mode=str(data.get("mode", "transformer")),
                    muted_heads=data.get("muted_heads", []),
                    seed=data.get("seed"),
                    selection_mode=str(data.get("selection_mode", "most_likely")),
                )
                self._send_json(200, result)
            elif self.path == "/append":
                self._send_json(
                    200,
                    {
                        "updated_story": engine.append_word(
                            data.get("story", ""), data.get("word", "")
                        )
                    },
                )
            elif self.path == "/custom-ngram":
                self._send_json(
                    200,
                    engine.custom_ngram_train_and_generate(
                        corpus_text=data.get("corpus_text", ""),
                        prompt=data.get("prompt", ""),
                        temperature=float(data.get("temperature", 0.8)),
                        repetition_penalty=float(data.get("repetition_penalty", 1.2)),
                        steps=int(data.get("steps", 12)),
                    ),
                )
            else:
                self._send_json(404, {"error": "Not found"})

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            print(f"[server] {self.address_string()} - {format % args}")

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Story Council server (stdlib HTTP) running at http://{host}:{port}")
    print(f"TurboWarp Extension URL: http://{host}:{port}/llm_blocks.js")
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the 5-Head Story Council server.")
    parser.add_argument("--checkpoints-dir", type=Path, default=Path("checkpoints"))
    parser.add_argument("--host", type=str, default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    engine = StoryEngine(checkpoints_dir=args.checkpoints_dir)
    print("Engine health:", engine.health())

    try:
        import uvicorn

        app = create_fastapi_app(engine)
        print(f"Story Council FastAPI server running at http://{args.host}:{args.port}")
        print(f"TurboWarp Extension URL: http://{args.host}:{args.port}/llm_blocks.js")
        uvicorn.run(app, host=args.host, port=args.port)
    except ImportError:
        run_stdlib_server(engine, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
