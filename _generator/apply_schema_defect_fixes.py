"""Apply schema_rules.fix_defects to every sitemap page (2026-12-04 site health audit).

    python apply_schema_defect_fixes.py            # report
    python apply_schema_defect_fixes.py --write

Fills missing Article image/datePublished/author/headline, missing Service name, and
removes FAQPage blocks with an empty mainEntity. Idempotent. generate.py applies the
same rules at its write choke point, so regeneration keeps them.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema_rules

ROOT = Path(__file__).resolve().parent.parent


def sitemap_files():
    seen = set()
    for sm in sorted(ROOT.glob("sitemap-*.xml")):
        if "image" in sm.name:
            continue
        for url in re.findall(r"<loc>([^<]+)</loc>", sm.read_text(encoding="utf-8")):
            path = url.replace("https://clscre.com", "").lstrip("/")
            if path == "" or path.endswith("/"):
                path += "index.html"
            if path.endswith(".html"):
                seen.add(path)
    return sorted(seen)


def main():
    write = "--write" in sys.argv
    changed = 0
    for rel in sitemap_files():
        f = ROOT / rel
        if not f.exists():
            continue
        raw = f.read_bytes().decode("utf-8")
        new = schema_rules.apply_to_html(raw, rel)
        if new != raw:
            changed += 1
            if write:
                f.write_bytes(new.encode("utf-8"))
    print(("wrote" if write else "would change"), changed, "files")


if __name__ == "__main__":
    main()
