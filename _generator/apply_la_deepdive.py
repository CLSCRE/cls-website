#!/usr/bin/env python3
"""Restore the loan-type LA deep-dive section on 8 LA financing pages.

The 10/19 prune stripped the section and left only its comment. The rewritten
copy (verified facts only: Measure ULA per City Office of Finance, relocation
amounts deferred to LAHD, unsourced numbers cut) lives in
data/la_financing_deepdive.json and renders through templates/_la_deepdive.html,
the same partial city_financing.html includes, so a later generate.py run
produces the same section.

Idempotent (skips a page that already has id="la-deepdive"). Inserts right
after the comment the prune left behind. Preserves CRLF. --dry-run supported.
Usage: python apply_la_deepdive.py [--dry-run]
"""
import json
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

HERE = Path(__file__).resolve().parent
WEBSITE = HERE.parent
MARK = 'id="la-deepdive"'
ANCHOR = "<!-- LA FINANCING DEEP DIVE, loan-type-specific expert content -->"
CRLF = "\r\n"
LF = "\n"
SLUGS = [
    "bridge-loans", "construction-loans", "1031-exchange-bridge-loans",
    "hard-money-loans", "hud-fha-loans", "life-company-loans",
    "cmbs-loans", "net-lease-financing",
]


def main():
    dry = "--dry-run" in sys.argv
    data = json.loads((HERE / "data" / "la_financing_deepdive.json").read_text(encoding="utf-8"))
    env = Environment(
        loader=FileSystemLoader(str(HERE / "templates")),
        autoescape=False, trim_blocks=True, lstrip_blocks=True,
    )
    tpl = env.get_template("_la_deepdive.html")
    for slug in SLUGS:
        path = WEBSITE / "financing" / f"{slug}-los-angeles.html"
        text = path.read_bytes().decode("utf-8")
        crlf = CRLF in text
        t = text.replace(CRLF, LF)
        if MARK in t:
            print(f"skip (already has section): {slug}")
            continue
        if t.count(ANCHOR) != 1:
            print(f"NO ANCHOR: {slug}")
            continue
        block = tpl.render(la_deepdive=data[slug])
        t = t.replace(ANCHOR, ANCHOR + LF + block.rstrip(LF))
        if crlf:
            t = t.replace(LF, CRLF)
        if not dry:
            path.write_bytes(t.encode("utf-8"))
        print(f"{'would add' if dry else 'added'}: {slug}")


if __name__ == "__main__":
    main()
