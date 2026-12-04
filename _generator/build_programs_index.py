#!/usr/bin/env python3
"""Build /financing/ (financing/index.html), the Loan Programs index.

Added 2026-12-04 from the AEO audit (docs/automation/aeo_audit_2026-12-03, fix 6). Before this,
/financing/ 301ed to the rates page and AI answer engines had no single page that says what CLS
does. Claude-User fetched /financing/ and /financing 100 times in a week and hit a redirect or a 404.

Reuses the site chrome (head scripts, nav, footer) from comparisons/index.html so the nav and
footer stay in step with the rest of the site, then swaps the head metadata, JSON-LD and main.
Only confirmed facts appear in the table: $2 million floor, 1,000+ lenders, bridge 75% of value and
cost and 10 to 21 days, construction 75% of cost (HUD 85%), broker and correspondent, never the
lender of record, not affiliated with cls.loans. Rates are deliberately not shown here; the table
links to the rates page and each program page instead, so this page cannot contradict them.

Idempotent: rebuilds the file from the chrome source every run.
Run: python _generator/build_programs_index.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "comparisons" / "index.html"
OUT = ROOT / "financing" / "index.html"

URL = "https://clscre.com/financing/"
TITLE = "Commercial Loan Programs We Arrange | Commercial Lending Solutions"
DESC = ("Commercial Lending Solutions is a Los Angeles commercial mortgage broker and correspondent. "
        "We arrange bridge, construction, permanent, life company, CMBS, agency, HUD, mezzanine and "
        "preferred equity loans from $2 million to $100 million and up.")

ANSWER = ("Commercial Lending Solutions (CLS CRE) is a commercial mortgage broker and correspondent in Los Angeles. "
          "We arrange bridge, construction, permanent, life company, CMBS, agency, HUD, mezzanine and preferred "
          "equity loans from $2 million to $100 million and up, through more than 1,000 lenders. We are never the "
          "lender of record. We are not affiliated with cls.loans.")

# (name, page, what it is, key terms confirmed or labeled by layer)
PROGRAMS = [
    ("Bridge", "bridge-loans.html", "Short term, interest only financing that carries a property to a permanent loan or a sale.",
     "Up to 75% of value and cost. Typically closes in 10 to 21 days."),
    ("Construction", "construction-loans.html", "Ground up and heavy rehab financing, funded in draws as work is completed.",
     "Up to 75% of cost. HUD 221(d)(4) up to 85% of cost."),
    ("Permanent", "permanent-loans.html", "Long term financing on stabilized property from banks, life companies, agencies and CMBS.",
     "Fixed or floating, sized to the property's income."),
    ("Life company", "life-company-loans.html", "Long term, fixed rate loans from life insurance companies on stabilized, high quality property.",
     "Placed through correspondent relationships. Life company lenders often set minimums above CLS's $2 million."),
    ("CMBS", "cmbs-loans.html", "Non-recourse, fixed rate conduit loans pooled and sold as securities.",
     "Non-recourse on most property types."),
    ("Agency", "agency-loans.html", "Fannie Mae and Freddie Mac multifamily loans.",
     "Multifamily only. Long term, fixed or floating."),
    ("HUD and FHA", "hud-fha-loans.html", "Government insured multifamily loans, including 223(f) refinance and 221(d)(4) new construction.",
     "Long, fully amortizing terms. Up to 85% of cost on new construction."),
    ("Debt fund", "debt-fund-loans.html", "Non-bank lenders that fund transitional and complex deals on flexible underwriting.",
     "Often used for bridge and value-add business plans."),
    ("Mezzanine", "mezzanine.html", "Subordinate debt that sits behind the senior loan and fills the leverage gap.",
     "Priced above senior debt. See the program page for sizing."),
    ("Preferred equity", "preferred-equity.html", "Equity position with a priority return, used to close the gap between senior debt and the sponsor's equity.",
     "Structured with a waterfall. See the program page for sizing."),
    ("Hard money", "hard-money-loans.html", "Asset based, fast closing loans from private lenders.",
     "Speed and flexibility over price."),
    ("Net lease", "net-lease-financing.html", "Financing on single tenant properties backed by long term leases.",
     "Sized to the lease and tenant credit."),
    ("Senior housing", "senior-housing-financing.html", "Financing for assisted living, independent living and memory care.",
     "Sized to operations and the operator."),
    ("Self storage", "self-storage-financing.html", "Acquisition, construction and refinance loans on self storage facilities.",
     "Bank, life company, CMBS and bridge options."),
]

PROPERTY = [("Multifamily", "../property/multifamily.html"), ("Industrial", "../property/industrial.html"),
            ("Retail", "../property/retail.html"), ("Office", "../property/office.html"),
            ("Mixed-use", "../property/mixed-use.html"), ("Hospitality", "../property/hospitality.html")]

LA = [("Commercial mortgage broker in Los Angeles", "commercial-mortgage-broker-los-angeles.html"),
      ("Bridge loans in Los Angeles", "bridge-loans-los-angeles.html"),
      ("Construction loans in Los Angeles", "construction-loans-los-angeles.html"),
      ("Permanent loans in Los Angeles", "permanent-loans-los-angeles.html"),
      ("Life company loans in Los Angeles", "life-company-loans-los-angeles.html"),
      ("CMBS loans in Los Angeles", "cmbs-loans-los-angeles.html"),
      ("Multifamily loans in Los Angeles", "multifamily-loans-los-angeles.html")]

FAQ = [
    ("What loan programs does Commercial Lending Solutions arrange?",
     "Bridge, construction, permanent, life company, CMBS, agency, HUD, mezzanine and preferred equity loans, "
     "from $2 million to $100 million and up, placed with outside lenders."),
    ("Is Commercial Lending Solutions a lender?",
     "No. It is a commercial mortgage broker and correspondent and is never the lender of record."),
    ("What is the minimum loan size?",
     "$2 million. Individual lenders and programs can set higher minimums."),
    ("How many lenders does CLS work with?", "More than 1,000."),
    ("How fast can a bridge loan close?", "Typically 10 to 21 days."),
    ("Is CLS the same company as cls.loans?",
     "No. Commercial Lending Solutions (CLS CRE) in Los Angeles is not affiliated with cls.loans in Charlotte, "
     "North Carolina, or any other firm with a similar name."),
]


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def jsonld(obj) -> str:
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False) + "\n</script>"


def build_main() -> str:
    rows = "\n".join(
        f'      <tr><th scope="row"><a href="../financing/{p}">{esc(n)}</a></th><td>{esc(w)}</td><td>{esc(k)}</td></tr>'
        for n, p, w, k in PROGRAMS)
    prop = "\n".join(f'    <a href="{h}" class="cross-link-card reveal"><div class="cl-title">{esc(n)}</div>'
                     f'<div class="cl-sub">{esc(n)} loan terms and lenders</div></a>' for n, h in PROPERTY)
    la = "\n".join(f'    <a href="../financing/{h}" class="cross-link-card reveal"><div class="cl-title">{esc(n)}</div></a>'
                   for n, h in LA)
    faq = "\n".join(f'  <h3>{esc(q)}</h3>\n  <p>{esc(a)}</p>' for q, a in FAQ)
    return f'''<main id="main-content">
<nav class="breadcrumbs" aria-label="Breadcrumb">
<ol>
  <li><a href="../index.html">Home</a></li>
  <li><span>Loan Programs</span></li>
</ol>
</nav>

<section class="page-hero">
<div class="section-inner">
  <div class="section-label reveal">Loan Programs</div>
  <h1 class="reveal">Commercial Loan Programs We Arrange</h1>
  <p class="reveal" style="font-size:18px;line-height:1.6;color:var(--gray-700);max-width:880px"><strong>Quick answer:</strong> {esc(ANSWER)}</p>
  <p class="reveal" style="font-size:14px;color:var(--gray-600)">Reviewed by Trevor Damyan, Commercial Mortgage Broker. Updated December 2026.</p>
  <a href="../apply.html" class="btn-primary reveal">Get Quotes from Multiple Lenders &rarr;</a>
</div>
</section>

<section class="content-section">
<div class="section-inner">
  <h2 class="section-title reveal">Programs at a glance</h2>
  <p>CLS arranges loans from $2 million. Some lenders and programs set higher minimums, so each program page shows what applies to that product. For current indicative rates see the <a href="../financing/commercial-mortgage-rates.html">commercial mortgage rates page</a>.</p>
  <div style="overflow-x:auto">
  <table class="data-table" style="width:100%;border-collapse:collapse">
    <thead><tr><th scope="col" style="text-align:left">Program</th><th scope="col" style="text-align:left">What it is</th><th scope="col" style="text-align:left">Key terms</th></tr></thead>
    <tbody>
{rows}
    </tbody>
  </table>
  </div>
  <p style="margin-top:16px">Not sure which fits? Read <a href="../financing/debt-and-equity-placement.html">how CLS places debt and equity</a>, compare <a href="../comparisons/cmbs-vs-life-company-vs-agency-debt.html">CMBS, life company and agency debt</a>, or see <a href="../comparisons/commercial-mortgage-broker-vs-bank.html">a broker versus going to a bank</a>.</p>
</div>
</section>

<section class="content-section">
<div class="section-inner">
  <h2 class="section-title reveal">Loans we have closed</h2>
  <p>Every closing described on this site is a real CLS CRE transaction, with borrower names withheld. Browse the <a href="../blog/case-studies.html">case study library</a> or the <a href="../la-california-closed-deals.html">Los Angeles and California closed deals</a>.</p>
</div>
</section>

<section class="content-section">
<div class="section-inner">
  <h2 class="section-title reveal">Programs by property type</h2>
  <div class="cross-link-grid">
{prop}
  </div>
</div>
</section>

<section class="content-section">
<div class="section-inner">
  <h2 class="section-title reveal">Los Angeles</h2>
  <div class="cross-link-grid">
{la}
  </div>
</div>
</section>

<section class="content-section">
<div class="section-inner">
  <h2 class="section-title reveal">How we place a loan</h2>
  <ol>
    <li>Intake and underwriting call: we learn the property, the business plan and the sponsor.</li>
    <li>Lender selection: we run the request across the lenders that fit, from more than 1,000 sources.</li>
    <li>Term sheets: you compare the offers side by side.</li>
    <li>Diligence: third party reports, title and legal work.</li>
    <li>Closing and funding.</li>
  </ol>
  <p>Details are on the <a href="../financing/commercial-loan-process.html">commercial loan process page</a>.</p>
</div>
</section>

<section class="content-section">
<div class="section-inner">
  <h2 class="section-title reveal">Frequently asked questions</h2>
{faq}
</div>
</section>

<section class="cta-section">
<div class="section-inner" style="position:relative;z-index:1">
  <h2>Talk to a Broker About Your Deal</h2>
  <p>Tell us about your transaction. We will run it across the lenders that fit and send back side by side terms.</p>
  <a href="../apply.html" class="btn-primary">Apply for Financing &rarr;</a>
  <div style="margin-top:20px">
    <a href="tel:+13107584042" style="color:rgba(255,255,255,.7);text-decoration:none;font-size:14px">Call: 310.758.4042</a>
  </div>
</div>
</section></main>
'''


def main() -> None:
    html = SRC.read_text(encoding="utf-8")

    # head metadata
    old_title = "CRE Financing Comparisons | Commercial Lending Solutions"
    old_desc = re.search(r'<meta name="description" content="([^"]*)">', html).group(1)
    head_end = html.index("</head>")
    head, rest = html[:head_end], html[head_end:]
    head = head.replace(old_title, TITLE).replace(old_desc, esc(DESC))
    head = head.replace("https://clscre.com/comparisons/index.html", URL)

    # swap the CollectionPage and BreadcrumbList blocks
    blocks = list(re.finditer(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', head, re.S))
    drop = [b for b in blocks if '"CollectionPage"' in b.group(1) or '"BreadcrumbList"' in b.group(1)]
    assert len(drop) == 2, f"expected CollectionPage and BreadcrumbList blocks, found {len(drop)}"
    new_ld = "\n".join([
        jsonld({"@context": "https://schema.org", "@type": "CollectionPage", "name": "Commercial Loan Programs We Arrange",
                "url": URL, "description": DESC,
                "isPartOf": {"@type": "WebSite", "url": "https://clscre.com"},
                "about": {"@id": "https://clscre.com/#organization"},
                "mainEntity": {"@type": "ItemList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": n,
                     "url": f"https://clscre.com/financing/{p}"} for i, (n, p, _, _) in enumerate(PROGRAMS)]}}),
        jsonld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}),
        jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://clscre.com"},
            {"@type": "ListItem", "position": 2, "name": "Loan Programs", "item": URL}]}),
    ])
    first, last = drop[0], drop[1]
    head = head[:first.start()] + new_ld + head[last.end():]

    # swap main
    full = head + rest
    m0 = full.index('<main id="main-content">')
    m1 = full.index("</main>", m0) + len("</main>")
    full = full[:m0] + build_main().rstrip("\n") + full[m1:]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(full, encoding="utf-8")
    print(f"wrote {OUT} ({len(full)} bytes)")


if __name__ == "__main__":
    main()
