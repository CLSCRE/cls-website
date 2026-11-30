#!/usr/bin/env python3
"""Build Markdown twins (.md) of live, indexable HTML pages on clscre.com.

Why: AI agents ask for a page as Markdown. Cloudflare's Markdown for Agents already answers
"Accept: text/markdown", but agents also guess "<page>.md" and Peec's agent readiness audit looks for a
rel="alternate" Link header pointing at a Markdown twin. Cloudflare cannot rewrite a ".md" URL into the
converter, so the twins are static files built here from the HTML. clscre.com/_headers gives every
"/*.md" the right Content-Type, the robots.txt Content-Signal and Content-Usage values, and noindex.

Usage (run from website/ or anywhere):
  python _generator/generate_markdown_twins.py --out OUTDIR [--ref origin/main] [--urls-file live200.txt]

  --ref        read HTML from this git ref instead of the working tree (use origin/main on a shared checkout).
  --urls-file  one absolute URL per line; only these URLs get a twin. Default: every URL in the segmented
               sitemaps (sitemap-index.xml) found in the same source.
  --out        directory the .md files are written to, mirroring the site paths. Nothing else is touched.

Twin path rule: /x/y.html -> /x/y.md, / -> /index.md, /x/ -> /x/index.md.
Skipped on purpose: noindex pages, /landing/, pages the 2-hourly rate bot rewrites (AUTO_UPDATED), redirect stubs.
Run this again after any batch of page regeneration, then commit the .md files (never git add -A).
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

BASE = "https://clscre.com"

# Pages whose body is rewritten by the 2-hourly rate bot: a static twin would go stale, so none is built.
AUTO_UPDATED = {"market-data.html", "rates.html", "financing/permanent-loans-los-angeles.html"}
SKIP_PREFIXES = ("landing/", "docs/", "_generator/", ".hermes/")

DROP = {"script", "style", "noscript", "svg", "form", "button", "input", "select", "textarea",
        "iframe", "template", "canvas", "video", "audio", "picture", "img", "link", "meta", "head"}
BLOCK = {"p", "div", "section", "article", "main", "nav", "header", "footer", "aside", "ul", "ol", "li",
         "table", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "hr", "details", "summary",
         "figure", "figcaption", "dl", "dt", "dd", "address", "fieldset", "thead", "tbody", "tr"}
# Elements that are page chrome or live widgets, not content.
DROP_CLASS = re.compile(r"(^|\s)(breadcrumbs|sticky-cta|newsletter-bar|skip-link|rate-?table|rate-widget|qrtable|"
                        r"rt-|idx-|ticker|exit-intent|cookie|chatbot)", re.I)


def ws(s):
    return re.sub(r"\s+", " ", s)


def inline(node):
    if isinstance(node, Comment):
        return ""
    if isinstance(node, NavigableString):
        return ws(str(node))
    if not isinstance(node, Tag):
        return ""
    name = node.name
    if name in DROP or dropped(node):
        return ""
    if name == "br":
        return "\n"
    inner = "".join(inline(c) for c in node.children)
    if name == "a":
        text = inner.strip()
        href = (node.get("href") or "").strip()
        if not text or not href or href.startswith(("#", "javascript:")):
            return inner
        return f"[{text}]({urljoin(BASE + '/', href)})"
    if name in ("strong", "b") and inner.strip():
        return f"**{inner.strip()}**" + (" " if inner.endswith(" ") else "")
    if name in ("em", "i") and inner.strip():
        return f"*{inner.strip()}*" + (" " if inner.endswith(" ") else "")
    if name == "code" and inner.strip():
        return f"`{inner.strip()}`"
    return inner


def dropped(tag):
    cls = " ".join(tag.get("class") or [])
    return bool(DROP_CLASS.search(cls)) or bool(DROP_CLASS.search(tag.get("id") or ""))


def clean(text):
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def blocks(node, out, indent=""):
    """Append markdown blocks for node's children to out."""
    buf = []

    def flush():
        t = clean("".join(buf))
        buf.clear()
        if t:
            out.append(indent + t)

    for c in node.children:
        if isinstance(c, Comment):
            continue
        if isinstance(c, NavigableString):
            buf.append(ws(str(c)))
            continue
        if not isinstance(c, Tag) or c.name in DROP or dropped(c):
            continue
        n = c.name
        if n not in BLOCK:
            buf.append(inline(c))
            continue
        flush()
        if n in ("h1", "h2", "h3", "h4", "h5", "h6"):
            t = clean(inline(c))
            if t:
                out.append("#" * int(n[1]) + " " + t)
        elif n == "p" or n == "address":
            t = clean(inline(c))
            if t:
                out.append(indent + t)
        elif n in ("ul", "ol"):
            lst(c, out, indent)
        elif n == "table":
            tbl(c, out)
        elif n == "blockquote":
            sub = []
            blocks(c, sub)
            out.append("\n".join("> " + l if l else ">" for l in "\n\n".join(sub).split("\n")))
        elif n == "pre":
            out.append("```\n" + c.get_text().strip("\n") + "\n```")
        elif n == "hr":
            continue
        elif n == "details":
            s = c.find("summary")
            if s:
                t = clean(inline(s))
                if t:
                    out.append("**" + t + "**")
            sub = []
            blocks(c, sub, indent)
            out.extend(x for x in sub if not (s and x.strip() == clean(inline(s))))
        elif n == "summary":
            continue
        elif n == "dl":
            for d in c.find_all(["dt", "dd"], recursive=False):
                t = clean(inline(d))
                if t:
                    out.append(("**" + t + "**") if d.name == "dt" else t)
        else:  # div, section, article, nav, footer, li outside a list, figure, ...
            blocks(c, out, indent)
    flush()


def lst(node, out, indent):
    lines = []

    def walk(ul, depth):
        ordered = ul.name == "ol"
        i = 0
        for li in ul.find_all("li", recursive=False):
            i += 1
            own = []
            subs = []
            for c in li.children:
                if isinstance(c, Tag) and c.name in ("ul", "ol"):
                    subs.append(c)
                elif isinstance(c, Tag) and c.name in BLOCK:
                    own.append(inline(c) + " ")
                else:
                    own.append(inline(c))
            t = clean("".join(own))
            if t:
                marker = f"{i}." if ordered else "-"
                lines.append("  " * depth + f"{marker} {t}")
            for s in subs:
                walk(s, depth + 1)

    walk(node, 0)
    if lines:
        out.append("\n".join(indent + l for l in lines))


def tbl(node, out):
    rows = []
    for tr in node.find_all("tr"):
        cells = [clean(inline(td)).replace("|", "\\|").replace("\n", " ") for td in tr.find_all(["th", "td"])]
        if any(cells):
            rows.append(cells)
    if not rows:
        return
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    out.append("| " + " | ".join(rows[0]) + " |\n| " + " | ".join(["---"] * width) + " |\n"
               + "\n".join("| " + " | ".join(r) + " |" for r in rows[1:]))


def page_to_md(html, url):
    soup = BeautifulSoup(html.lstrip("\ufeff"), "lxml")
    robots = soup.find("meta", attrs={"name": re.compile("^robots$", re.I)})
    if robots and "noindex" in (robots.get("content") or "").lower():
        return None, "noindex"
    canon = soup.find("link", rel="canonical")
    if canon and canon.get("href") and canon["href"].rstrip("/") != url.rstrip("/"):
        return None, "canonical points elsewhere (redirect stub or duplicate)"
    title = clean(soup.title.get_text()) if soup.title else ""
    d = soup.find("meta", attrs={"name": "description"})
    desc = clean(d.get("content") or "") if d else ""
    main = soup.find("main") or soup.body
    if main is None:
        return None, "no body"
    for t in main.find_all(True):
        pass
    out = []
    blocks(main, out)
    body = "\n\n".join(x for x in out if x.strip())
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    if len(body) < 200:
        return None, "too little content"
    parts = body.split("\n\n")
    h1 = next((i for i, p in enumerate(parts) if p.startswith("# ")), None)
    if h1 is None:
        heading = "# " + (title.split("|")[0].strip() or url)
        pre, rest = [], parts
    else:
        heading = parts[h1].replace("\n", " ")
        # Short blocks before the H1 are eyebrow labels; keep only a byline or dated line.
        pre = [p for p in parts[:h1] if len(p) < 160 and (p.startswith("By ") or re.search(r"20\d\d", p))]
        rest = parts[h1 + 1:]
    doc = heading + "\n\n"
    if desc:
        doc += "> " + desc + "\n\n"
    for p in pre:
        doc += p + "\n\n"
    doc += "\n\n".join(rest) + "\n\n"
    doc += (f"Source: {url}\n\nMarkdown copy of the HTML page above, generated "
            f"{datetime.date.today().isoformat()}. The live page is authoritative for current rates and figures.\n")
    return doc, "ok"


def url_to_paths(url):
    """-> (html path in repo, md path)"""
    p = url.replace(BASE, "").lstrip("/")
    if p == "" or p.endswith("/"):
        return p + "index.html", p + "index.md"
    if p.endswith(".html"):
        return p, p[:-5] + ".md"
    return None, None


class Source:
    def __init__(self, ref, root):
        self.ref, self.root = ref, root

    def read(self, rel):
        if self.ref:
            r = subprocess.run(["git", "show", f"{self.ref}:{rel}"], cwd=self.root, capture_output=True)
            return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
        f = Path(self.root) / rel
        return f.read_text(encoding="utf-8", errors="replace") if f.exists() else None


def sitemap_urls(src):
    idx = src.read("sitemap-index.xml") or ""
    urls = set()
    for seg in re.findall(r"<loc>" + re.escape(BASE) + r"/(sitemap-[^<]+)</loc>", idx):
        if seg == "sitemap-images.xml":
            continue
        urls.update(re.findall(r"<loc>([^<]+)</loc>", src.read(seg) or ""))
    return sorted(urls)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref", default=None)
    ap.add_argument("--urls-file", default=None)
    a = ap.parse_args()
    root = Path(__file__).resolve().parent.parent
    src = Source(a.ref, root)
    urls = ([u.strip() for u in open(a.urls_file, encoding="utf-8") if u.strip()]
            if a.urls_file else sitemap_urls(src))
    out = Path(a.out)
    made, skipped = [], {}
    for url in urls:
        hp, mp = url_to_paths(url)
        if not hp or hp.startswith(SKIP_PREFIXES) or hp in AUTO_UPDATED:
            skipped[url] = "excluded path"
            continue
        html = src.read(hp)
        if html is None:
            skipped[url] = "no file"
            continue
        doc, why = page_to_md(html, url)
        if doc is None:
            skipped[url] = why
            continue
        f = out / mp
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(doc, encoding="utf-8", newline="\n")
        made.append(mp)
    man = {"generated": datetime.date.today().isoformat(), "count": len(made),
           "ref": a.ref or "working tree", "paths": sorted(made)}
    (out / "_markdown_twins_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8", newline="\n")
    print(f"twins written: {len(made)}  skipped: {len(skipped)}")
    reasons = {}
    for v in skipped.values():
        reasons[v] = reasons.get(v, 0) + 1
    print(reasons)


if __name__ == "__main__":
    sys.exit(main())
