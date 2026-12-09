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
