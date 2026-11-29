"""Dating notices on the desk-set rate pages, from data (2026-11-29 generator sweep).

Four rate pages carry figures the automated rate table does not price (hard money,
bridge-to-perm, net lease, portfolio). Each says so in a "How this page is dated." notice
placed right under the page's "Rates are illustrative ranges" line. The notices were hand
edits (156ec8d3761, 11/26) with no source, so the archived rate page generator, which builds
these pages from additional_rate_pages.json, would have dropped them.

Source: _generator/data/rate_page_notices.json (page path -> notice inner HTML).
Idempotent: an existing notice is replaced with the data text; a page without one gets it
inserted after the italic "Rates are illustrative" paragraph. generate.py runs this at the
end of every build.

    python apply_rate_page_notices.py            # report
    python apply_rate_page_notices.py --write    # apply
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data" / "rate_page_notices.json"

_OPEN = '<p style="font-size:13px;color:var(--gray-600,#475569);margin-top:8px"><strong>How this page is dated.</strong> '
_EXISTING = re.compile(re.escape(_OPEN) + r".*?</p>", re.S)
_ANCHOR = re.compile(r'(<p style="[^"]*font-style:italic">Rates are illustrative ranges[^<]*(?:<[^/][^>]*>[^<]*</[^>]+>[^<]*)*</p>)', re.S)


def notice_html(inner: str) -> str:
    return f"{_OPEN}{inner}</p>"


def apply_one(html: str, inner: str) -> tuple[str, str]:
    want = notice_html(inner)
    if _EXISTING.search(html):
        new = _EXISTING.sub(lambda m: want, html, count=1)
        return new, ("kept" if new == html else "updated")
    m = _ANCHOR.search(html)
    if not m:
        return html, "no-anchor"
    nl = "\r\n" if "\r\n" in html else "\n"
    return html[: m.end()] + nl + "  " + want + html[m.end():], "inserted"


def run(root: Path = ROOT, write: bool = True) -> dict:
    pages = json.loads(DATA.read_text(encoding="utf-8"))["pages"]
    stats: dict[str, int] = {}
    for rel, inner in pages.items():
        p = Path(root) / rel
        if not p.exists():
            stats["missing"] = stats.get("missing", 0) + 1
            continue
        raw = p.read_bytes().decode("utf-8")
        new, what = apply_one(raw, inner)
        stats[what] = stats.get(what, 0) + 1
        if write and new != raw:
            p.write_bytes(new.encode("utf-8"))
    return stats


if __name__ == "__main__":
    print(run(write="--write" in sys.argv))
