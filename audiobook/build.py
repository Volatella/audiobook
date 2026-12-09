"""Build an audiobook: chunk -> synthesize (resumable, parallel) -> concatenate."""
from __future__ import annotations

import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .text import chunk_text
from .tts import Backend


def build(text: str, out: Path, backend: Backend, workers: int = 4, max_chars: int = 2000,
          title: str | None = None, progress=print) -> Path:
    chunks = chunk_text(text, max_chars)
    if not chunks:
        raise ValueError("document contains no text")
    work = out.with_suffix(out.suffix + ".parts")
    work.mkdir(parents=True, exist_ok=True)
    files = [work / f"{i:06d}-{hashlib.sha1(c.encode()).hexdigest()[:10]}.{backend.ext}"
             for i, c in enumerate(chunks)]
    done = 0

    def job(i: int) -> None:
        nonlocal done
        f = files[i]
        if not f.exists() or f.stat().st_size == 0:  # resume support
            tmp = f.with_name(f.stem + ".tmp." + backend.ext)
            for attempt in range(3):
                try:
                    backend.synth(chunks[i], tmp)
                    break
                except Exception:
                    if attempt == 2:
                        raise
            tmp.rename(f)
        done += 1
        progress(f"[{done}/{len(chunks)}] chunk {i + 1} ready")

    with ThreadPoolExecutor(max(1, workers)) as ex:
        list(ex.map(job, range(len(chunks))))

    listing = work / "list.txt"
    listing.write_text("".join(f"file '{f.name}'\n" for f in files))
    meta = ["-metadata", f"title={title}"] if title else []
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(listing), *meta, "-c:a", "libmp3lame", "-b:a", "64k", str(out)],
                   check=True)
    return out
