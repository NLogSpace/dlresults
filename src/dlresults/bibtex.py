"""A minimal BibTeX parser and formatter, sufficient for DBLP-style entries."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape


class BibError(ValueError):
    pass


@dataclass
class BibEntry:
    key: str
    type: str
    fields: dict[str, str]

    def get(self, name: str) -> str | None:
        v = self.fields.get(name)
        return clean(v) if v is not None else None

    @property
    def authors(self) -> list[str]:
        raw = self.fields.get("author") or self.fields.get("editor") or ""
        names = [a.strip() for a in re.split(r"\s+and\s+", clean(raw)) if a.strip()]
        out = []
        for n in names:
            if "," in n:
                last, first = (p.strip() for p in n.split(",", 1))
                n = f"{first} {last}"
            out.append(n)
        return out

    @property
    def short(self) -> str:
        """Short citation label, e.g. 'Lutz 2008' or 'Baader et al. 2005'."""
        last = [a.split()[-1] if a.split() else a for a in self.authors]
        year = self.get("year") or "n.d."
        if not last:
            who = self.get("title") or self.key
        elif len(last) == 1:
            who = last[0]
        elif len(last) == 2:
            who = f"{last[0]} & {last[1]}"
        else:
            who = f"{last[0]} et al."
        return f"{who} {year}"

    @property
    def url(self) -> str | None:
        doi = self.get("doi")
        if doi:
            return doi if doi.startswith("http") else f"https://doi.org/{doi}"
        return self.get("url")

    def html(self) -> str:
        """Full formatted citation as HTML."""
        parts = []
        authors = self.authors
        if authors:
            a = ", ".join(authors[:-1]) + (" and " if len(authors) > 1 else "") + authors[-1]
            parts.append(escape(a) + ".")
        title = self.get("title")
        if title:
            parts.append(f"<span class=\"bib-title\">{escape(title)}</span>.")
        venue = self.get("journal") or self.get("booktitle") or self.get("publisher") \
            or self.get("school") or self.get("howpublished")
        if venue:
            v = f"<i>{escape(venue)}</i>"
            vol, num, pages = self.get("volume"), self.get("number"), self.get("pages")
            if vol:
                v += f" {escape(vol)}"
                if num:
                    v += f"({escape(num)})"
            if pages:
                v += f": {escape(pages)}"
            parts.append(v + ".")
        year = self.get("year")
        if year:
            parts.append(escape(year) + ".")
        note = self.get("note")
        if note:
            parts.append(escape(note) + ".")
        return " ".join(parts)


_ACCENTS = {
    '"': {"a": "ä", "o": "ö", "u": "ü", "A": "Ä", "O": "Ö", "U": "Ü", "e": "ë", "i": "ï"},
    "'": {"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú", "E": "É", "c": "ć", "n": "ń", "s": "ś"},
    "`": {"a": "à", "e": "è", "i": "ì", "o": "ò", "u": "ù"},
    "^": {"a": "â", "e": "ê", "i": "î", "o": "ô", "u": "û"},
    "~": {"n": "ñ", "a": "ã", "o": "õ"},
    "c": {"c": "ç", "C": "Ç"},
    "v": {"c": "č", "s": "š", "z": "ž", "r": "ř", "C": "Č", "S": "Š", "Z": "Ž"},
}
_SPECIAL = {r"\ss": "ß", r"\o": "ø", r"\O": "Ø", r"\aa": "å", r"\AA": "Å", r"\ae": "æ",
            r"\l": "ł", r"\L": "Ł", r"\&": "&", r"\%": "%", r"\_": "_", r"\i": "ı"}


def clean(value: str) -> str:
    """Convert common LaTeX markup in a field value to plain Unicode text."""
    s = value

    def accent(m: re.Match) -> str:
        cmd, letter = m.group(1), m.group(2)
        return _ACCENTS.get(cmd, {}).get(letter, letter)

    s = re.sub(r"\\([\"'`^~cv])\s*\{?\\?([A-Za-z])\}?", accent, s)
    for k, v in sorted(_SPECIAL.items(), key=lambda kv: -len(kv[0])):
        s = re.sub(re.escape(k) + r"(?![A-Za-z])\s*", v, s)
    s = s.replace("---", "—").replace("--", "–").replace("~", " ")
    s = s.replace("{", "").replace("}", "")
    return " ".join(s.split())


def parse(text: str) -> dict[str, BibEntry]:
    entries: dict[str, BibEntry] = {}
    i, n = 0, len(text)
    while True:
        at = text.find("@", i)
        if at < 0:
            break
        m = re.compile(r"@\s*([A-Za-z]+)\s*([{(])").match(text, at)
        if not m:
            i = at + 1
            continue
        etype = m.group(1).lower()
        close = "}" if m.group(2) == "{" else ")"
        i = m.end()
        if etype in ("comment", "preamble", "string"):
            i = _skip_balanced(text, i - 1, m.group(2), close)
            continue
        km = re.compile(r"\s*([^,\s]+)\s*,").match(text, i)
        if not km:
            raise BibError(f"missing key after @{etype} near position {at}")
        key = km.group(1)
        i = km.end()
        fields: dict[str, str] = {}
        while True:
            fm = re.compile(r"\s*(?:([A-Za-z][\w-]*)\s*=\s*)?").match(text, i)
            i = fm.end()
            if i >= n:
                raise BibError(f"unterminated entry '{key}'")
            if text[i] == close:
                i += 1
                break
            name = fm.group(1)
            if not name:
                raise BibError(f"malformed field in entry '{key}' near position {i}")
            value, i = _value(text, i, key)
            fields[name.lower()] = value
            sm = re.compile(r"\s*,?").match(text, i)
            i = sm.end()
        if key in entries:
            raise BibError(f"duplicate BibTeX key '{key}'")
        entries[key] = BibEntry(key, etype, fields)
    return entries


def _skip_balanced(text: str, i: int, open_: str, close: str) -> int:
    depth = 0
    while i < len(text):
        if text[i] == open_:
            depth += 1
        elif text[i] == close:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return i


def _value(text: str, i: int, key: str) -> tuple[str, int]:
    """Parse a field value: {...}, "..." or a bare word/number, joined with #."""
    parts = []
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            raise BibError(f"unterminated value in entry '{key}'")
        c = text[i]
        if c == "{":
            end = _skip_balanced(text, i, "{", "}")
            parts.append(text[i + 1:end - 1])
            i = end
        elif c == '"':
            j, depth = i + 1, 0
            while j < len(text) and not (text[j] == '"' and depth == 0):
                depth += {"{": 1, "}": -1}.get(text[j], 0)
                j += 1
            parts.append(text[i + 1:j])
            i = j + 1
        else:
            m = re.compile(r"[\w.:-]+").match(text, i)
            if not m:
                raise BibError(f"malformed value in entry '{key}' near position {i}")
            parts.append(m.group(0))
            i = m.end()
        m = re.compile(r"\s*#").match(text, i)
        if not m:
            return "".join(parts), i
        i = m.end()
