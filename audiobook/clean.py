"""Text normalization so TTS reads naturally."""
from __future__ import annotations

import re
from collections import Counter

ABBREV = {
    "Mr.": "Mister", "Mrs.": "Missus", "Ms.": "Miz", "Dr.": "Doctor", "Prof.": "Professor",
    "St.": "Saint", "Jr.": "Junior", "Sr.": "Senior", "vs.": "versus", "etc.": "et cetera",
    "e.g.": "for example", "i.e.": "that is", "approx.": "approximately", "No.": "Number",
}
ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
SCALES = [(10**12, "trillion"), (10**9, "billion"), (10**6, "million"), (1000, "thousand"), (100, "hundred")]


def number_words(n: int) -> str:
    if n < 0:
        return "minus " + number_words(-n)
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    for val, name in SCALES:
        if n >= val:
            head = f"{number_words(n // val)} {name}"
            rest = n % val
            return head + (" " + ("and " if rest < 100 and val == 100 else "") + number_words(rest) if rest else "")
    raise AssertionError


def _year(n: int) -> str:
    hi, lo = divmod(n, 100)
    if lo == 0:
        return number_words(hi) + " hundred"
    return number_words(hi) + " " + ("oh " + ONES[lo] if lo < 10 else number_words(lo))


def _num(m: re.Match) -> str:
    raw = m.group(0)
    cur, body, suffix = m.group("cur"), m.group("n").replace(",", ""), m.group("suf") or ""
    if "." in body:
        whole, frac = body.split(".", 1)
        words = number_words(int(whole or 0)) + " point " + " ".join(ONES[int(d)] for d in frac)
    else:
        n = int(body)
        if not cur and not suffix and 1100 <= n <= 2099 and "," not in raw and n % 1000 >= 10 or n in (1900, 2000) and not cur:
            words = _year(n) if not (2000 <= n <= 2009) else number_words(n)
        else:
            words = number_words(n)
    if suffix == "%":
        words += " percent"
    if cur == "$":
        words += " dollar" + ("" if body == "1" else "s")
    return words


_NUM = re.compile(r"(?P<cur>\$)?(?<![\w.])(?P<n>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?P<suf>%)?(?![\w])")


def normalize(text: str) -> str:
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # de-hyphenate line breaks
    text = re.sub(r"https?://\S+", "link", text)
    for k, v in ABBREV.items():
        text = re.sub(r"(?<!\w)" + re.escape(k), v, text)
    text = text.replace("&", " and ")
    return _NUM.sub(_num, text)


def strip_page_furniture(pages: list[str]) -> str:
    """Remove page numbers and headers/footers repeated on many pages."""
    def key(line: str) -> str:
        return re.sub(r"\d+", "#", line.strip().lower())

    counts = Counter()
    for p in pages:
        ls = [l for l in p.splitlines() if l.strip()]
        counts.update({key(l) for l in ls[:1] + ls[-1:]})
    limit = max(3, len(pages) // 2)
    out = []
    for p in pages:
        ls = [l for l in p.splitlines() if l.strip()]
        edge = {0, len(ls) - 1}
        lines = [l for i, l in enumerate(ls)
                 if not (i in edge and counts[key(l)] >= limit)
                 and not re.fullmatch(r"\s*(page\s*)?\d+\s*", l, re.I)]
        out.append("\n".join(lines))
    return "\n\n".join(out)
