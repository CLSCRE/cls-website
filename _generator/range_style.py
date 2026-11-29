"""Numeric ranges read "X to Y", never "X - Y" (Trevor's no-dash rule, 2026-11-29 generator sweep).

A spaced hyphen between two numbers ("7.75% - 11.75%", "$2MM - $100MM+", "6 - 36 months")
reads as a dash. This rewrites it as "7.75% to 11.75%", "$2M to $100M+", "6 to 36 months".

Only a real range is touched: the left value must be smaller than the right one. Arithmetic
in worked examples ("$5,000,000 - $4,000,000", "6.00% - 4.00%") runs high to low and stays.
Hyphenated compounds and tight ranges ("30-day", "65-75%") have no spaces and are never
matched. CSS (<style>, style="...") and JavaScript are left alone, so calc(100% - 48px)
survives; JSON-LD is text and is converted.

Used three ways:
  1. to_ranges(text) on data strings (loan_types.json, articles.json, glossary.json).
  2. scrub_tree(WEBSITE_DIR) from generate.py's final self-healing pass, next to dash_scrub.
  3. lastmod_sidecar.normalize() applies it, so a "-" vs "to" rewrite is never counted as
     a content change and cannot move a page's date.

Standalone:  python range_style.py <file-or-dir> ...   (rewrites in place, prints counts)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

_NUM = r"\$?\d[\d,]*(?:\.\d+)?(?:MM|[%MBKkx])?\+?"
_RANGE = re.compile(r"(?<![\w.$-])(" + _NUM + r")\s+-\s+(" + _NUM + r")(?![\w])")
_MULT = {"MM": 1e6, "M": 1e6, "B": 1e9, "K": 1e3, "k": 1e3}

# Regions never touched: style blocks, non JSON-LD scripts, style attributes.
_PROTECT = re.compile(
    r"<style\b.*?</style>"
    r"|<script\b(?![^>]*application/ld\+json)[^>]*>.*?</script>"
    r"|\sstyle\s*=\s*\"[^\"]*\""
    r"|\sstyle\s*=\s*'[^']*'",
    re.S | re.I,
)


def _unit(tok: str) -> str:
    m = re.search(r"(MM|[%MBKkx])\+?$", tok)
    return m.group(1) if m else ""


def _value(tok: str, unit: str) -> float:
    core = re.sub(r"[^\d.]", "", tok.split("+")[0].rstrip("%MBKkx"))
    if core.count(".") > 1 or not core or core == ".":
        raise ValueError(tok)
    return float(core) * _MULT.get(unit, 1.0)


def _mm(tok: str) -> str:
    return re.sub(r"(\d)MM\b", r"\1M", tok) if tok.startswith("$") else tok


def _fix(m: re.Match) -> str:
    a, b = m.group(1), m.group(2)
    ua, ub = _unit(a), _unit(b)
    # a unit-less left side borrows the right side's unit ("8 - 14%", "$2 - $5M")
    if not ua and ub:
        ua = ub
    # mixed units that cannot be compared (a percent against a multiplier): leave alone
    if {ua, ub} - {"", "M", "MM", "B", "K", "k"} and ua != ub:
        return m.group(0)
    try:
        va, vb = _value(a, ua), _value(b, ub)
    except ValueError:
        return m.group(0)
    if not va < vb:
        return m.group(0)  # subtraction in a worked example, not a range
    return f"{_mm(a)} to {_mm(b)}"


def to_ranges_plain(text: str) -> tuple[str, int]:
    n = 0

    def f(m):
        nonlocal n
        out = _fix(m)
        if out != m.group(0):
            n += 1
        return out

    return _RANGE.sub(f, text), n


def to_ranges(text: str) -> tuple[str, int]:
    """HTML-aware: converts text, attributes and JSON-LD, skips CSS and JavaScript."""
    if " - " not in text and not re.search(r"\s-\s", text):
        return text, 0
    out, last, total = [], 0, 0
    for m in _PROTECT.finditer(text):
        seg, k = to_ranges_plain(text[last:m.start()])
        out.append(seg)
        out.append(m.group(0))
        total += k
        last = m.end()
    seg, k = to_ranges_plain(text[last:])
    out.append(seg)
    total += k
    return "".join(out), total


def to_ranges_obj(obj):
    """Apply to every string in a loaded JSON structure. Returns (obj, count)."""
    if isinstance(obj, str):
        return to_ranges(obj)
    total = 0
    if isinstance(obj, list):
        for i, v in enumerate(obj):
            obj[i], k = to_ranges_obj(v)
            total += k
    elif isinstance(obj, dict):
        for key, v in obj.items():
            obj[key], k = to_ranges_obj(v)
            total += k
    return obj, total


def scrub_file(path: Path) -> int:
    try:
        raw = path.read_bytes().decode("utf-8")
    except (UnicodeDecodeError, OSError):
        return 0
    new, n = to_ranges(raw)
    if n and new != raw:
        path.write_bytes(new.encode("utf-8"))
        return n
    return 0


def scrub_tree(root, patterns=("*.html",), exclude_dirs=frozenset({"_generator", ".git", "node_modules", "_archive"})):
    root = Path(root)
    files = ranges = 0
    for pat in patterns:
        for p in root.rglob(pat):
            if exclude_dirs & set(p.relative_to(root).parts):
                continue
            n = scrub_file(p)
            if n:
                files += 1
                ranges += n
    return files, ranges


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python range_style.py <file-or-dir> [more ...]")
    tf = tr = 0
    for arg in sys.argv[1:]:
        p = Path(arg)
        if p.is_dir():
            f, r = scrub_tree(p)
        else:
            r = scrub_file(p)
            f = 1 if r else 0
        tf += f
        tr += r
    print(f"{tf} files, {tr} ranges rewritten")
