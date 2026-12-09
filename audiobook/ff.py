"""Locate ffmpeg: system install, else the copy bundled by imageio-ffmpeg."""
from __future__ import annotations

import functools
import re
import shutil
import subprocess
from pathlib import Path


@functools.lru_cache(None)
def ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        raise RuntimeError("ffmpeg not found; install ffmpeg or `pip install imageio-ffmpeg`") from e


def duration(path: Path) -> float:
    """Audio duration in seconds, by decoding (accurate; needs only ffmpeg)."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path), "-f", "null", "-"],
                       capture_output=True, text=True)
    times = re.findall(r"time=(\d+):(\d+):([\d.]+)", r.stderr)
    if not times:
        raise RuntimeError(f"cannot read duration of {path}")
    h, m, s = times[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)
