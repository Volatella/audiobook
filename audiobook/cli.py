from __future__ import annotations

import argparse
from pathlib import Path

from . import __version__
from .build import build
from .clean import normalize
from .text import load_document
from .tts import BACKENDS, get_backend, list_voices


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="audiobook", description="Turn any document into an MP3 audiobook.")
    if argv is None and len(__import__("sys").argv) == 1:
        from .gui import main as gui

        return gui()  # double-clicked with no arguments: open the window
    ap.add_argument("input", nargs="?", help="document (.txt, .md, .html, .epub, .pdf)")
    ap.add_argument("-o", "--output", help="output .mp3 or .m4b (default: <input>.mp3)")
    ap.add_argument("-b", "--backend", choices=sorted(BACKENDS), default="edge")
    ap.add_argument("-v", "--voice", help="voice name (e.g. en-GB-RyanNeural)")
    ap.add_argument("-r", "--rate", default="+0%", help="speed change, e.g. +20%%")
    ap.add_argument("-j", "--jobs", type=int, default=4, help="parallel synthesis workers")
    ap.add_argument("--chunk", type=int, default=2000, help="max characters per chunk")
    ap.add_argument("--split", action="store_true", help="also write one MP3 per chapter")
    ap.add_argument("--cover", help="cover image (jpg/png) to embed")
    ap.add_argument("--no-clean", action="store_true", help="skip abbreviation/number expansion")
    ap.add_argument("--list-voices", nargs="?", const="", metavar="LANG",
                    help="list voices (optionally filtered, e.g. en-GB) and exit")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    if a.list_voices is not None:
        print("\n".join(list_voices(a.list_voices)))
        return 0
    if not a.input:
        ap.error("input document required")
    src = Path(a.input)
    out = Path(a.output) if a.output else src.with_suffix(".mp3")
    text = load_document(src)
    if not a.no_clean:
        text = normalize(text)
    build(text, out, get_backend(a.backend, a.voice, a.rate), a.jobs, a.chunk, title=src.stem, split=a.split,
          cover=Path(a.cover) if a.cover else None)
    print(f"Audiobook written to {out}")
    return 0
