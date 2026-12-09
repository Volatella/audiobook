"""Build an audiobook: chapters -> chunks -> synthesize (resumable, parallel) -> MP3 with chapters."""
from __future__ import annotations

import hashlib
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .text import chunk_text, split_chapters
from .tts import Backend


def duration(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def fmt_eta(elapsed: float, done: int, total: int) -> str:
    left = int(elapsed / done * (total - done)) if done else 0
    h, rem = divmod(left, 3600)
    return f"{h}:{rem // 60:02d}:{rem % 60:02d}"


def _esc(s: str) -> str:
    return re.sub(r"([=;#\\\n])", r"\\\1", s)


def _concat(files: list[Path], listing: Path, out: Path, meta: list[str],
            chapters: Path | None = None, cover: Path | None = None) -> None:
    listing.write_text("".join(f"file '{f.resolve()}'\n" for f in files))
    m4 = out.suffix.lower() in {".m4b", ".m4a"}
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing)]
    maps = ["-map", "0:a"]
    n = 1
    if chapters:
        cmd += ["-i", str(chapters)]
        maps += ["-map_metadata", str(n), "-map_chapters", str(n)]
        n += 1
    if cover:
        cmd += ["-i", str(cover)]
        maps += ["-map", f"{n}:v", "-c:v", "mjpeg", "-disposition:v", "attached_pic"]
    codec = (["-c:a", "aac", "-b:a", "64k", "-f", "mp4"] if m4
             else ["-c:a", "libmp3lame", "-b:a", "64k", "-id3v2_version", "3"])
    subprocess.run(cmd + maps + meta + codec + [str(out)], check=True)


def build(text: str, out: Path, backend: Backend, workers: int = 4, max_chars: int = 2000,
          title: str | None = None, progress=print, split: bool = False,
          cover: Path | None = None) -> Path:
    chapters = [(t, chunk_text(b, max_chars)) for t, b in split_chapters(text)]
    chapters = [(t, c) for t, c in chapters if c]
    if not chapters:
        raise ValueError("document contains no text")
    work = out.with_suffix(out.suffix + ".parts")
    work.mkdir(parents=True, exist_ok=True)
    jobs: list[tuple[str, Path]] = []
    chap_files: list[list[Path]] = []
    for ci, (_, chunks) in enumerate(chapters):
        fs = []
        for i, c in enumerate(chunks):
            f = work / f"{ci:04d}-{i:05d}-{hashlib.sha1(c.encode()).hexdigest()[:10]}.{backend.ext}"
            fs.append(f)
            jobs.append((c, f))
        chap_files.append(fs)
    done = 0
    lock = threading.Lock()
    t0 = time.monotonic()

    def job(item: tuple[str, Path]) -> None:
        nonlocal done
        chunk, f = item
        if not f.exists() or f.stat().st_size == 0:  # resume support
            tmp = f.with_name(f.stem + ".tmp." + backend.ext)
            for attempt in range(3):
                try:
                    backend.synth(chunk, tmp)
                    break
                except Exception:
                    if attempt == 2:
                        raise
            tmp.rename(f)
        with lock:
            done += 1
            progress(f"[{done}/{len(jobs)}] {done * 100 // len(jobs)}% "
                     f"ETA {fmt_eta(time.monotonic() - t0, done, len(jobs))}")

    with ThreadPoolExecutor(max(1, workers)) as ex:
        list(ex.map(job, jobs))

    # chapter metadata (ID3 CHAP frames)
    meta = [";FFMETADATA1"]
    if title:
        meta.append(f"title={_esc(title)}")
    t = 0.0
    for (ct, _), fs in zip(chapters, chap_files):
        d = sum(duration(f) for f in fs)
        meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(t * 1000)}",
                 f"END={int((t + d) * 1000)}", f"title={_esc(ct)}"]
        t += d
    mfile = work / "chapters.txt"
    mfile.write_text("\n".join(meta) + "\n")
    all_files = [f for fs in chap_files for f in fs]
    _concat(all_files, work / "list.txt", out, [], mfile, cover)

    if split:
        cdir = out.with_suffix("")
        cdir.mkdir(exist_ok=True)
        for n, ((ct, _), fs) in enumerate(zip(chapters, chap_files), 1):
            name = re.sub(r"[^\w\- ]+", "", ct).strip()[:60] or "chapter"
            _concat(fs, work / f"list{n}.txt", cdir / f"{n:03d} - {name}.mp3",
                    ["-metadata", f"title={ct}", "-metadata", f"track={n}"], cover=cover)
    return out
