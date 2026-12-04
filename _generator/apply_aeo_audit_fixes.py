#!/usr/bin/env python3
"""AEO audit fixes, 2026-12-04 (docs/automation/aeo_audit_2026-12-03, master report fixes 4 and 5).

Three idempotent edits, each on an explicit list of files and guarded by a marker:

  1. Entity line on the national and LA program pages and the property pages: "CLS is a commercial
     mortgage broker and correspondent, never the lender of record, not affiliated with cls.loans."
     (Audit conflict 19: almost no program page said it; the namesake cls.loans bridge page out-cited
     CLS's own 67 to 10 in Peec.)
  2. "Closed deal case studies" block on program pages, fed by data/case_study_index.json through the
     same rule as LinkGovernor.case_studies_for (templates/financing_conversion_page.html already
     renders the block; the live pages predate it, so zero program pages linked a case study).
     Studies under the $2 million floor are skipped so the block does not contradict the stated minimum.
     The empty "Selected closings" shell (heading with no cards) is replaced by the block.
  3. On each of the 64 live case study pages: a "Case Studies" breadcrumb (visible and JSON-LD) that links
     the hub, and a link to the study's own program page at the top of "Related Financing".

Usage: python apply_aeo_audit_fixes.py [--dry-run]
"""
import json
import re
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent
DRY = "--dry-run" in sys.argv
MIN_AMOUNT = 2_000_000

NATIONAL = ["bridge-loans", "construction-loans", "permanent-loans", "life-company-loans", "cmbs-loans", "agency-loans",
            "hud-fha-loans", "debt-fund-loans", "mezzanine", "preferred-equity", "hard-money-loans", "net-lease-financing",
            "senior-housing-financing", "self-storage-financing", "multifamily-loans", "private-lending",
            "middle-market-loans"]
LA = ["bridge-loans-los-angeles", "construction-loans-los-angeles", "permanent-loans-los-angeles",
      "life-company-loans-los-angeles", "cmbs-loans-los-angeles", "multifamily-loans-los-angeles",
      "commercial-mortgage-broker-los-angeles"]
PROPERTY = ["multifamily", "industrial", "retail", "office", "mixed-use", "hospitality", "multifamily-los-angeles"]

SHORT = {"bridge-loans": "Bridge", "construction-loans": "Construction", "permanent-loans": "Permanent",
         "life-company-loans": "Life company", "cmbs-loans": "CMBS", "mezzanine": "Mezzanine",
         "multifamily-loans": "Multifamily", "net-lease-financing": "Net lease",
         "senior-housing-financing": "Senior housing"}

ENTITY_MARK = "<!-- cls-entity-line -->"
CLOSINGS_MARK = "<!-- cls-aeo-closings -->"
CRUMB_MARK = "<!-- cls-aeo-crumb -->"


def entity_html(plural: bool) -> str:
    what = "these loans" if plural else "this loan"
    return (f'<p class="cls-entity-line" style="font-size:15px;line-height:1.55;margin:14px 0 0;max-width:780px">{ENTITY_MARK}'
            f"Commercial Lending Solutions (CLS CRE) is a commercial mortgage broker and correspondent in Los Angeles. "
            f"We arrange {what} with outside lenders and are never the lender of record. "
            f"We are not affiliated with cls.loans in Charlotte, North Carolina.</p>")


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def write(path: Path, text: str, log: list, what: str) -> None:
    log.append(f"{what}: {path.relative_to(WEB).as_posix()}")
    if not DRY:
        path.write_text(text, encoding="utf-8", newline="")


# ---------------------------------------------------------------- 1. entity line
def apply_entity(log: list, skipped: list) -> None:
    targets = [(WEB / "financing" / f"{s}.html", False) for s in NATIONAL + LA] + \
              [(WEB / "property" / f"{s}.html", True) for s in PROPERTY]
    for path, plural in targets:
        if not path.exists():
            skipped.append(f"entity: missing {path.relative_to(WEB).as_posix()}")
            continue
        html = path.read_text(encoding="utf-8")
        if ENTITY_MARK in html:
            continue
        if re.search(r"not affiliated with cls\.loans", html, re.I):
            continue
        # Pages that already carry the lender-of-record line only need the namesake sentence.
        already_broker = re.search(r"never the lender of record", html, re.I) is not None
        block = entity_html(plural)
        if already_broker:
            block = (f'<p class="cls-entity-line" style="font-size:15px;line-height:1.55;margin:14px 0 0;max-width:780px">'
                     f"{ENTITY_MARK}Commercial Lending Solutions (CLS CRE) in Los Angeles is not affiliated with cls.loans in "
                     f"Charlotte, North Carolina.</p>")
        m = re.search(r'(<div class="page-tldr[^>]*>.*?</div>)', html, re.S)
        if m:
            new = html[:m.end()] + "\n      " + block + html[m.end():]
        else:
            h = re.search(r"</h1>", html)
            if not h:
                skipped.append(f"entity: no anchor {path.relative_to(WEB).as_posix()}")
                continue
            new = html[:h.end()] + "\n  " + block + html[h.end():]
        write(path, new, log, "entity")


# ---------------------------------------------------------------- 2. closings block
def load_index() -> list:
    return json.loads((WEB / "_generator" / "data" / "case_study_index.json").read_text(encoding="utf-8"))


def pick(index, loan_slug: str, la: bool, limit: int = 4) -> list:
    pool = [r for r in index if loan_slug in r.get("loan_slugs", []) and r.get("amount", 0) >= MIN_AMOUNT
            and (WEB / "blog" / f"{r['slug']}.html").exists()]
    pool.sort(key=lambda r: -r.get("amount", 0))
    if la:
        local = [r for r in pool if r.get("city_slug") == "los-angeles"]
        if len(local) < 2:
            local += [r for r in pool if r not in local and "California" in r.get("location", "")]
        pool = local
    return pool[:limit]


def cards(recs: list) -> str:
    out = []
    for r in recs:
        sub = " &middot; ".join(x for x in (esc(r.get("amount_display", "")), esc(r.get("location", ""))) if x)
        out.append(f'      <a href="../blog/{r["slug"]}.html" class="cross-link-card reveal">\n'
                   f'        <div class="cl-title">{esc(r["title"])}</div>\n        <div class="cl-sub">{sub}</div>\n      </a>')
    return "\n".join(out)


def closings_pf(name: str, recs: list) -> str:
    return (f'<section class="pf-section" id="case-studies">{CLOSINGS_MARK}\n  <div class="pf-wrap">\n'
            f'    <div class="pf-deal-heading">\n      <div>\n        <div class="pf-kicker">Closed deal case studies</div>\n'
            f'        <h2>Real {name.lower()} closings, with the actual terms.</h2>\n      </div>\n'
            f'      <a class="pf-text-link" href="../blog/case-studies.html">All case studies &rarr;</a>\n    </div>\n'
            f'    <div class="cross-link-grid">\n{cards(recs)}\n    </div>\n  </div>\n</section>\n')


def closings_generic(name: str, recs: list) -> str:
    return (f'<section class="content-section" id="case-studies">{CLOSINGS_MARK}\n<div class="section-inner">\n'
            f'  <h2 class="section-title reveal">Real {name.lower()} closings, with the actual terms</h2>\n'
            f'  <div class="cross-link-grid">\n{cards(recs)}\n  </div>\n'
            f'  <p style="margin-top:14px"><a href="../blog/case-studies.html">All case studies &rarr;</a></p>\n'
            f'</div>\n</section>\n\n')


def apply_closings(log: list, skipped: list) -> None:
    index = load_index()
    for slug in NATIONAL + LA:
        if slug == "commercial-mortgage-broker-los-angeles":
            continue
        la = slug.endswith("-los-angeles")
        base = slug[: -len("-los-angeles")] if la else slug
        if base not in SHORT:
            continue
        path = WEB / "financing" / f"{slug}.html"
        if not path.exists():
            continue
        html = path.read_text(encoding="utf-8")
        if CLOSINGS_MARK in html:
            continue
        recs = pick(index, base, la)
        if len(recs) < 2:
            skipped.append(f"closings: only {len(recs)} usable studies for {slug}")
            continue
        name = SHORT[base]
        is_pf = 'class="pf-section' in html
        block = closings_pf(name, recs) if is_pf else closings_generic(name, recs)
        # replace the empty "Selected closings" shell when it has no cards
        shell = re.search(r'<section class="pf-section" id="track-record">.*?</section>\s*', html, re.S)
        if shell and 'class="pf-deal"' not in shell.group(0):
            new = html[:shell.start()] + block + "\n" + html[shell.end():]
        else:
            anchor = None
            for a in ('<!-- cls-hub-compare -->', '<section class="pf-section pf-paper" id="markets">',
                      '<section class="cta-section"'):
                i = html.find(a)
                if i != -1:
                    anchor = i
                    break
            if anchor is None:
                skipped.append(f"closings: no anchor {slug}")
                continue
            new = html[:anchor] + block + "\n" + html[anchor:]
        write(path, new, log, f"closings({len(recs)})")


# ---------------------------------------------------------------- 3. case study pages
PROGRAM_FOR = [("life-company-loans", "Life Company Loans"), ("cmbs-loans", "CMBS Loans"), ("mezzanine", "Mezzanine Financing"),
               ("construction-loans", "Construction Loans"), ("bridge-loans", "Bridge Loans"),
               ("permanent-loans", "Permanent Loans")]
OVERRIDE = {  # slug -> program slug (classification fixes found while reading the inventory)
    "little-tokyo-retail-cmbs-refinance-los-angeles-case-study": "cmbs-loans",
    "owner-user-hard-money-takeout-houston-case-study": "hard-money-loans",
}
LABEL = dict(PROGRAM_FOR) | {"hard-money-loans": "Hard Money Loans"}


def apply_case_studies(log: list, skipped: list) -> None:
    for r in load_index():
        path = WEB / "blog" / f"{r['slug']}.html"
        if not path.exists():
            skipped.append(f"case study missing: {r['slug']}")
            continue
        html = path.read_text(encoding="utf-8")
        if CRUMB_MARK in html:
            continue
        new = html
        # visible breadcrumb: add "Case Studies" between Insights and the title
        crumb = ('  <li><a href="https://clscre.com/blog/index.html">Insights</a></li>\n')
        if crumb in new:
            new = new.replace(crumb, crumb + f'  <li>{CRUMB_MARK}<a href="https://clscre.com/blog/case-studies.html">Case Studies</a></li>\n', 1)
        else:
            skipped.append(f"crumb anchor: {r['slug']}")
        # JSON-LD breadcrumb: insert position 3 and renumber the title crumb
        old_ld = '{"@type":"ListItem","position":2,"name":"Insights","item":"https://clscre.com/blog/"},{"@type":"ListItem","position":3,'
        if old_ld in new:
            new = new.replace(old_ld,
                              '{"@type":"ListItem","position":2,"name":"Insights","item":"https://clscre.com/blog/"},'
                              '{"@type":"ListItem","position":3,"name":"Case Studies","item":"https://clscre.com/blog/case-studies.html"},'
                              '{"@type":"ListItem","position":4,', 1)
        else:
            skipped.append(f"crumb ld: {r['slug']}")
        # sidebar: own program page first in Related Financing
        prog = OVERRIDE.get(r["slug"]) or next((s for s, _ in PROGRAM_FOR if s in r.get("loan_slugs", [])), None)
        if prog and (WEB / "financing" / f"{prog}.html").exists() and f"/financing/{prog}.html" not in new:
            ul = re.search(r'(<h4>Related Financing</h4>\s*<ul[^>]*>\s*)', new)
            if ul:
                li = ('<li style="padding:4px 0;border-bottom:1px solid var(--gray-100)"><a href="https://clscre.com/financing/'
                      f'{prog}.html" style="font-size:13px;color:var(--navy);text-decoration:none;font-weight:500">'
                      f'{LABEL[prog]} overview</a></li>\n          ')
                new = new[:ul.end()] + li + new[ul.end():]
            else:
                skipped.append(f"sidebar anchor: {r['slug']}")
        if new != html:
            write(path, new, log, "case study")


def main() -> None:
    log, skipped = [], []
    apply_entity(log, skipped)
    apply_closings(log, skipped)
    apply_case_studies(log, skipped)
    print("\n".join(log))
    print(f"\n{len(log)} edits{' (dry run)' if DRY else ''}; {len(skipped)} skipped")
    for s in skipped:
        print("  skip:", s)


if __name__ == "__main__":
    main()
