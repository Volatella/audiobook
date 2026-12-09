import shutil, subprocess
from pathlib import Path
import pytest
from audiobook.text import chunk_text
from audiobook.cli import main


def test_chunk_limits():
    text = ("Sentence number one. " * 500 + "\n\n") * 3 + "x" * 5000
    chunks = chunk_text(text, 300)
    assert all(len(c) <= 300 for c in chunks)
    assert "".join(chunks).replace(" ", "") == text.replace(" ", "").replace("\n", "")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg required")
def test_end_to_end(tmp_path: Path):
    doc = tmp_path / "book.txt"
    doc.write_text("Chapter one.\n\n" + "It was a dark night. " * 200)
    assert main([str(doc), "-b", "silent", "--chunk", "500"]) == 0
    out = tmp_path / "book.mp3"
    assert out.stat().st_size > 0


def test_split_chapters():
    from audiobook.text import split_chapters
    ch = split_chapters("Preface text.\n\nChapter 1\n\nOne.\n\n# Chapter Two\n\nTwo.")
    assert [t for t, _ in ch] == ["Introduction", "Chapter 1", "Chapter Two"]
    assert split_chapters("no heads")[0][0] == "Full text"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg required")
def test_chapters_embedded(tmp_path: Path):
    doc = tmp_path / "b.md"
    doc.write_text("# Chapter One\n\nHello there. " * 3 + "\n\n# Chapter Two\n\nBye now.")
    assert main([str(doc), "-b", "silent", "--split"]) == 0
    r = subprocess.run(["ffprobe", "-v", "error", "-show_chapters", "-of", "csv",
                        str(tmp_path / "b.mp3")], capture_output=True, text=True)
    assert r.stdout.count("chapter") == 2 and "Chapter Two" in r.stdout
    assert len(list((tmp_path / "b").glob("*.mp3"))) == 2
