"""Text-to-speech backends. Each returns raw audio bytes for one chunk."""
from __future__ import annotations

import asyncio
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .ff import ffmpeg


class Backend:
    ext = "mp3"

    def synth(self, text: str, out: Path) -> None:  # pragma: no cover
        raise NotImplementedError


class EdgeBackend(Backend):
    """Microsoft Edge neural voices (online, free, high quality)."""

    def __init__(self, voice: str = "en-US-AriaNeural", rate: str = "+0%"):
        self.voice, self.rate = voice, rate

    def synth(self, text: str, out: Path) -> None:
        import edge_tts

        asyncio.run(edge_tts.Communicate(text, self.voice, rate=self.rate).save(str(out)))


class EspeakBackend(Backend):
    """Offline fallback using espeak-ng/espeak + ffmpeg."""

    def __init__(self, voice: str = "en", rate: str = "+0%"):
        self.voice = voice
        self.exe = shutil.which("espeak-ng") or shutil.which("espeak")
        if not self.exe:
            raise RuntimeError("espeak-ng not installed")
        pct = int(rate.strip("%") or 0)
        self.wpm = str(int(175 * (1 + pct / 100)))

    def synth(self, text: str, out: Path) -> None:
        with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
            subprocess.run([self.exe, "-v", self.voice, "-s", self.wpm, "-w", wav.name, text], check=True)
            subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-i", wav.name, str(out)], check=True)


class SystemBackend(Backend):
    """Offline voices built into the OS: Windows SAPI, macOS `say`, else espeak."""

    def __init__(self, voice: str | None = None, rate: str = "+0%"):
        self.voice, self.pct = voice, int(rate.strip("%") or 0)
        if sys.platform not in ("win32", "darwin") and not (shutil.which("espeak-ng") or shutil.which("espeak")):
            raise RuntimeError("no offline voice found: install espeak-ng")

    def synth(self, text: str, out: Path) -> None:
        with tempfile.TemporaryDirectory() as d:
            txt, raw = Path(d) / "in.txt", Path(d) / ("a.aiff" if sys.platform == "darwin" else "a.wav")
            txt.write_text(text, encoding="utf-8")
            if sys.platform == "win32":
                sel = f"$s.SelectVoice('{self.voice}');" if self.voice else ""
                ps = ("Add-Type -AssemblyName System.Speech;"
                      "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;" + sel +
                      f"$s.Rate={max(-10, min(10, round(self.pct / 10)))};"
                      f"$s.SetOutputToWaveFile('{raw}');"
                      f"$s.Speak([IO.File]::ReadAllText('{txt}'));$s.Dispose()")
                subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            elif sys.platform == "darwin":
                cmd = ["say", "-r", str(int(180 * (1 + self.pct / 100))), "-f", str(txt), "-o", str(raw)]
                subprocess.run(cmd[:1] + (["-v", self.voice] if self.voice else []) + cmd[1:], check=True)
            else:
                EspeakBackend(self.voice or "en", f"{self.pct}%").synth(text, out)
                return
            subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-i", str(raw), str(out)], check=True)


def system_voices() -> list[str]:
    try:
        if sys.platform == "darwin":
            r = subprocess.run(["say", "-v", "?"], capture_output=True, text=True)
            return [l.split("  ")[0].strip() for l in r.stdout.splitlines() if l.strip()]
        if sys.platform == "win32":
            r = subprocess.run(["powershell", "-NoProfile", "-Command",
                                "Add-Type -AssemblyName System.Speech;(New-Object System.Speech.Synthesis."
                                "SpeechSynthesizer).GetInstalledVoices()|%{$_.VoiceInfo.Name}"],
                               capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return [l.strip() for l in r.stdout.splitlines() if l.strip()]
    except Exception:
        pass
    return []


class SilentBackend(Backend):
    """Test backend: silence proportional to text length (needs ffmpeg)."""

    def synth(self, text: str, out: Path) -> None:
        secs = max(0.2, len(text) / 150)
        subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        "anullsrc=r=24000:cl=mono", "-t", f"{secs:.2f}", str(out)], check=True)


BACKENDS = {"edge": EdgeBackend, "system": SystemBackend, "espeak": EspeakBackend, "silent": SilentBackend}


def get_backend(name: str, voice: str | None, rate: str) -> Backend:
    cls = BACKENDS[name]
    if cls is SilentBackend:
        return cls()
    return cls(voice, rate) if voice else cls(rate=rate)


FALLBACK_VOICES = ["en-US-AriaNeural", "en-US-GuyNeural", "en-US-JennyNeural", "en-GB-RyanNeural",
                   "en-GB-SoniaNeural", "en-AU-NatashaNeural", "en-IN-NeerjaNeural"]


def list_voices(lang: str = "") -> list[str]:
    """Edge voice names (online); falls back to a built-in list when offline."""
    try:
        import edge_tts

        names = sorted(v["ShortName"] for v in asyncio.run(edge_tts.list_voices()))
    except Exception:
        names = FALLBACK_VOICES
    return [n for n in names if n.lower().startswith(lang.lower())]
