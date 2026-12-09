"""Document loading and text chunking."""
from __future__ import annotations

import html
import re
from pathlib import Path


def load_document(path: str | Path) -> str:
    """Load text from .txt, .md, .html or .epub/.pdf (if optional libs are installed)."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext in {".html", ".htm"}:
        return strip_html(p.read_text(encoding="utf-8", errors="replace"))
    if ext == ".pdf":
        from pypdf import PdfReader  # optional dependency

        from .clean import strip_page_furniture

        return strip_page_furniture([pg.extract_text() or "" for pg in PdfReader(str(p)).pages])
    if ext == ".epub":
        import zipfile

        parts = []
        with zipfile.ZipFile(p) as z:
            for name in sorted(z.namelist()):
                if name.endswith((".xhtml", ".html", ".htm")):
                    parts.append(strip_html(z.read(name).decode("utf-8", "replace")))
        return "\n\n".join(parts)
    text = p.read_text(encoding="utf-8", errors="replace")
    if ext == ".md":
        text = re.sub(r"[*_`]+", "", text)
    return text


def strip_html(s: str) -> str:
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</h\d>|</div>", "\n\n", s)
    return html.unescape(re.sub(r"<[^>]+>", " ", s))


_SENT = re.compile(r"(?<=[.!?…])\s+")


def chunk_text(text: str, max_chars: int = 2000) -> list[str]:
    """Split text into chunks <= max_chars, breaking on paragraphs, then sentences, then words."""
    chunks: list[str] = []
    cur = ""

    def push(piece: str) -> None:
        nonlocal cur
        piece = piece.strip()
        if not piece:
            return
        if len(piece) > max_chars:
            for sub in _split_long(piece, max_chars):
                push(sub)
            return
        if cur and len(cur) + 1 + len(piece) > max_chars:
            chunks.append(cur)
            cur = piece
        else:
            cur = f"{cur} {piece}" if cur else piece

    for para in re.split(r"\n\s*\n", text):
        para = re.sub(r"\s+", " ", para).strip()
        if para:
            push(para)
    if cur:
        chunks.append(cur)
    return chunks


def _split_long(piece: str, max_chars: int) -> list[str]:
    sents = _SENT.split(piece)
    if len(sents) > 1:
        return sents
    words, out, cur = piece.split(" "), [], ""
    for w in words:
        while len(w) > max_chars:
            out.append(w[:max_chars]); w = w[max_chars:]
        if cur and len(cur) + 1 + len(w) > max_chars:
            out.append(cur); cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    if cur:
        out.append(cur)
    return out


_HEAD = re.compile(
    r"^\s*(?:#{1,2}\s+(?P<md>.+)|(?P<ch>(?:chapter|part|book|prologue|epilogue)\b[^\n]{0,80}))\s*$",
    re.I | re.M,
)


def split_chapters(text: str) -> list[tuple[str, str]]:
    """Return [(title, body)] using chapter-like headings; one chapter if none found."""
    marks = list(_HEAD.finditer(text))
    if not marks:
        return [("Full text", re.sub(r"^#+\s*", "", text, flags=re.M))]
    out = []
    pre = text[: marks[0].start()].strip()
    if pre:
        out.append(("Introduction", pre))
    for i, m in enumerate(marks):
        title = (m.group("md") or m.group("ch")).strip()
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = re.sub(r"^#+\s*", "", text[m.end():end], flags=re.M)
        out.append((title, title + ".\n\n" + body))
    return out
