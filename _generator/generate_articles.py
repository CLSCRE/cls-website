#!/usr/bin/env python3
"""
CLS CRE — Programmatic Blog Article Generator

Generates 195 market-specific blog articles from templates + city data:
  - 15 City Market Reports (Type A)
  - 90 City × Loan Type Guides (Type B) — 6 loan types × 15 cities
  - 90 City × Property Type Guides (Type C) — 6 property types × 15 cities

Merges with existing hand-written articles in articles.json.
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader


def pacific_today() -> date:
    """Today's date in America/Los_Angeles, regardless of the host clock.

    The GitHub Actions content bot runs on UTC — a naive date.today() there
    stamps TOMORROW's Pacific date on every page generated after 5pm PT
    (future-dated dateModified/lastReviewed across ~17k pages, plus daily
    churn diffs against locally-run regens).
    """
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Los_Angeles")).date()
    except Exception:  # no IANA tz data (e.g. Windows without the tzdata package)
        return date.today()


# ── Paths ──────────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data"
CONTENT_TEMPLATE_DIR = SCRIPT_DIR / "content_templates"

# ── Article definitions ────────────────────────────────────────────────

# Type A: City Market Reports (Tier 1 cities with full blog coverage)
MARKET_REPORT_CITIES = [
    "los-angeles", "new-york", "dallas", "phoenix", "houston",
    "miami", "atlanta", "chicago", "denver", "seattle",
    "austin", "nashville", "tampa", "charlotte", "boston",
    "fort-lauderdale", "west-palm-beach", "durham", "colorado-springs",
    "huntsville", "provo", "boulder", "reno", "ann-arbor", "madison",
    "des-moines", "lexington",
    "greenville-sc",
    "myrtle-beach",
    "wilmington-nc",
    "manchester-nh",
    "portland-me",
    "cape-coral",
    "columbia-mo",
    "springfield-mo",
    "sioux-falls",
    "fargo",
    "lincoln",
    "cedar-rapids", "fort-wayne", "south-bend",
    # Batch 1 expansion — major metros
    "san-diego", "san-francisco", "minneapolis", "portland", "las-vegas",
    "orlando", "raleigh", "salt-lake-city", "san-antonio", "kansas-city",
    "columbus", "indianapolis", "philadelphia", "washington-dc", "sacramento",
    # Batch 2 expansion — secondary metros
    "detroit", "baltimore", "st-louis", "pittsburgh", "jacksonville",
    "memphis", "new-orleans", "boise", "spokane", "albuquerque",
    "tucson", "richmond",
    # Batch 3 expansion — remaining Tier 2 metros
    "san-jose", "fort-worth", "cincinnati", "milwaukee", "oklahoma-city",
    "louisville", "knoxville", "savannah", "charleston", "omaha",
    # Batch 4 expansion — next Tier 2 metros
    "cleveland", "virginia-beach", "birmingham", "hartford", "tulsa",
    "honolulu", "el-paso", "riverside",
    # Batch 5 expansion — next Tier 2 metros
    "providence", "buffalo", "grand-rapids", "fresno",
    "greensboro", "akron", "sarasota", "baton-rouge",
    # Batch 6 expansion — next Tier 2 metros
    "rochester-ny", "worcester", "albany-ny", "bakersfield",
    "dayton", "fort-myers", "wichita", "chattanooga",
    # Batch 7 expansion — next Tier 2 metros
    "bridgeport", "stamford", "new-haven", "oxnard-ventura", "allentown-lehigh-valley",
    "mcallen", "stockton", "columbia-sc", "winston-salem",
    # Batch 8 expansion — next Tier 2 metros
    "little-rock", "lakeland", "ogden", "augusta",
    "syracuse", "toledo", "asheville", "pensacola",
    # Batch 9 expansion — next Tier 2 metros
    "shreveport", "fayetteville-nc", "montgomery", "roanoke",
    "charlottesville", "springfield-ma", "daytona-beach", "peoria",
    # Batch 10 expansion — next Tier 2 metros
    "lancaster-pa", "scranton", "harrisburg", "jackson",
    "fredericksburg", "burlington-vt", "evansville", "youngstown", "canton",
    # Batch 11 expansion — next Tier 2 metros
    "flint", "kalamazoo", "lansing", "green-bay", "appleton",
    "corpus-christi", "lubbock", "waco", "santa-barbara",
    # Batch 12 expansion — next Tier 2 metros
    "duluth", "rochester-mn", "wausau", "eau-claire", "rockford", "champaign-urbana",
    "quad-cities", "waterloo-ia", "sioux-city", "topeka", "flagstaff", "yuma",
    # Batch 13 expansion — final Tier 2 metros
    "midland", "abilene", "tyler", "beaumont", "killeen", "round-rock",
    "brownsville", "laredo", "san-luis-obispo", "santa-cruz", "palm-springs",
    # Batch 14 expansion — NJ + secondary WA/OR metros
    "newark", "jersey-city", "tacoma", "olympia", "bellingham",
    "eugene", "medford",
]

# All Tier 1 cities used across all guide types
ALL_CITIES = [
    "los-angeles", "new-york", "dallas", "phoenix", "houston",
    "miami", "atlanta", "chicago", "denver", "seattle",
    "austin", "nashville", "tampa", "charlotte", "boston",
    "fort-lauderdale", "west-palm-beach", "durham", "colorado-springs",
    "huntsville", "provo", "boulder", "reno", "ann-arbor", "madison",
    "des-moines", "lexington",
    "greenville-sc",
    "myrtle-beach",
    "wilmington-nc",
    "manchester-nh",
    "portland-me",
    "cape-coral",
    "columbia-mo",
    "springfield-mo",
    "sioux-falls",
    "fargo",
    "lincoln",
    "cedar-rapids", "fort-wayne", "south-bend",
    # Batch 1 expansion — major metros
    "san-diego", "san-francisco", "minneapolis", "portland", "las-vegas",
    "orlando", "raleigh", "salt-lake-city", "san-antonio", "kansas-city",
    "columbus", "indianapolis", "philadelphia", "washington-dc", "sacramento",
    # Batch 2 expansion — secondary metros
    "detroit", "baltimore", "st-louis", "pittsburgh", "jacksonville",
    "memphis", "new-orleans", "boise", "spokane", "albuquerque",
    "tucson", "richmond",
    # Batch 3 expansion — remaining Tier 2 metros
    "san-jose", "fort-worth", "cincinnati", "milwaukee", "oklahoma-city",
    "louisville", "knoxville", "savannah", "charleston", "omaha",
    # Batch 4 expansion — next Tier 2 metros
    "cleveland", "virginia-beach", "birmingham", "hartford", "tulsa",
    "honolulu", "el-paso", "riverside",
    # Batch 5 expansion — next Tier 2 metros
    "providence", "buffalo", "grand-rapids", "fresno",
    "greensboro", "akron", "sarasota", "baton-rouge",
    # Batch 6 expansion — next Tier 2 metros
    "rochester-ny", "worcester", "albany-ny", "bakersfield",
    "dayton", "fort-myers", "wichita", "chattanooga",
    # Batch 7 expansion — next Tier 2 metros
    "bridgeport", "stamford", "new-haven", "oxnard-ventura", "allentown-lehigh-valley",
    "mcallen", "stockton", "columbia-sc", "winston-salem",
    # Batch 8 expansion — next Tier 2 metros
    "little-rock", "lakeland", "ogden", "augusta",
    "syracuse", "toledo", "asheville", "pensacola",
    # Batch 9 expansion — next Tier 2 metros
    "shreveport", "fayetteville-nc", "montgomery", "roanoke",
    "charlottesville", "springfield-ma", "daytona-beach", "peoria",
    # Batch 10 expansion — next Tier 2 metros
    "lancaster-pa", "scranton", "harrisburg", "jackson",
    "fredericksburg", "burlington-vt", "evansville", "youngstown", "canton",
    # Batch 11 expansion — next Tier 2 metros
    "flint", "kalamazoo", "lansing", "green-bay", "appleton",
    "corpus-christi", "lubbock", "waco", "santa-barbara",
    # Batch 12 expansion — next Tier 2 metros
    "duluth", "rochester-mn", "wausau", "eau-claire", "rockford", "champaign-urbana",
    "quad-cities", "waterloo-ia", "sioux-city", "topeka", "flagstaff", "yuma",
    # Batch 13 expansion — final Tier 2 metros
    "midland", "abilene", "tyler", "beaumont", "killeen", "round-rock",
    "brownsville", "laredo", "san-luis-obispo", "santa-cruz", "palm-springs",
    # Batch 14 expansion — NJ + secondary WA/OR metros
    "newark", "jersey-city", "tacoma", "olympia", "bellingham",
    "eugene", "medford",
]

# Duplicate-city loser slugs (mirror of DUPLICATE_CITY_SLUGS in generate.py).
# These cities' /financing/, /property/ and /markets/ pages exist only under
# the winner slug; blog guides keep their own URLs but must LINK to winner
# pages or every product/hub href on them is a 404.
DUP_LINK_SLUG = {
    "greenville": "greenville-sc",
    "rockford": "rockford-il",
    "oxnard": "oxnard-ventura",
    "albany-ny": "albany",
}


def link_city(city):
    """City dict + link_slug: the slug under which its site pages exist."""
    return {**city, "link_slug": DUP_LINK_SLUG.get(city["slug"], city["slug"])}


# Loan slug → context key mapping
LOAN_TYPES_MAP = [
    ("bridge-loans", "bridge"),
    ("permanent-loans", "permanent"),
    ("construction-loans", "construction"),
    ("sba-loans", "sba"),
    ("mezzanine", "mezzanine"),
    ("specialty", "specialty"),
    ("agency-loans", "agency"),
    ("hud-fha-loans", "hud"),
    ("cmbs-loans", "cmbs"),
    ("life-company-loans", "life-company"),
    # 2026-05-28: bridge-to-perm uses bridge underwriting context (FAQs etc.)
    # but renders under its own distinct loan name + URL family.
    ("bridge-to-perm-loans", "bridge"),
    # 2026-06-18: expansion batch — high-search-volume loan types with zero city coverage
    ("hard-money-loans", "hard-money"),
    ("dscr-loans", "dscr"),
    ("fix-and-flip-loans", "fix-and-flip"),
    ("portfolio-loans", "portfolio"),
    ("net-lease-financing", "net-lease"),
    ("stated-income-loans", "stated-income"),
]

# Close-time phrasing per loan_key (used in blog-article FAQ builder)
CLOSE_TIME_PHRASES = {
    "bridge": "Bridge loans can close in as little as 10 to 21 days",
    "permanent": "Permanent loans typically close in 60-90 days",
    "construction": "Construction loans typically close in 45-90 days",
    "sba": "SBA loans typically close in 60-120 days",
    "mezzanine": "Mezzanine and preferred equity can close in 30-60 days",
    "specialty": "Specialty financing timelines vary widely, typically 30-90 days",
    "agency": "Agency loans (Fannie Mae and Freddie Mac) typically close in 45-90 days",
    "hud": "HUD/FHA loans have the longest timeline of any commercial program, typically closing in 6 to 9 months",
    "cmbs": "CMBS loans typically close in 60-90 days once the rate is locked",
    "life-company": "Life insurance company loans typically close in 45-90 days",
    "hard-money": "Hard money loans can close in as little as 5-10 business days",
    "dscr": "DSCR loans typically close in 21-45 days",
    "fix-and-flip": "Fix and flip loans can close in as little as 5-15 business days",
    "portfolio": "Portfolio loans typically close in 30-60 days",
    "net-lease": "Net lease financing typically closes in 45-75 days",
    "stated-income": "Stated income loans typically close in 21-45 days",
}

# Type B: 90 City × Loan Type Guides (6 loan types × 15 cities each)
LOAN_GUIDE_COMBOS = [
    (loan_slug, loan_key, city)
    for loan_slug, loan_key in LOAN_TYPES_MAP
    for city in ALL_CITIES
]

# Property slug → stats key mapping (handles mixed-use hyphen)
PROP_TYPES_MAP = [
    ("multifamily", "multifamily"),
    ("industrial", "industrial"),
    ("retail", "retail"),
    ("office", "office"),
    ("mixed-use", "mixed_use"),
    ("hospitality", "hospitality"),
    # 2026-05-28: MHC is underwritten as multifamily by agencies; parking
    # most often appears as part of mixed-use buildings. Alias stats keys
    # to those existing fields in article_city_data.json.
    ("manufactured-housing", "multifamily"),
    ("parking", "mixed_use"),
]

# Type C: 90 City × Property Type Guides (6 property types × 15 cities each)
PROPERTY_GUIDE_COMBOS = [
    (prop_slug, city)
    for prop_slug, _ in PROP_TYPES_MAP
    for city in ALL_CITIES
]

# Slug to stats key for property lookups
PROP_STATS_KEY = dict(PROP_TYPES_MAP)


def load_json(name: str):
    import rate_table  # single rate table: expands {rt:...} tokens, overlays loan_types ranges
    with open(DATA_DIR / name, "r", encoding="utf-8") as f:
        return rate_table.resolve_data(name, json.load(f))


def stagger_dates(start_date_str, count, interval_days):
    """Generate a list of ISO date strings starting from start_date, spaced interval_days apart."""
    start = date.fromisoformat(start_date_str)
    return [(start + timedelta(days=i * interval_days)).isoformat() for i in range(count)]


def build_market_report_faqs(city, data):
    """Generate FAQs for a city market report."""
    return [
        {
            "q": f"What is the commercial real estate market like in {city['city']} in 2026?",
            "a": f"The {city['city']} CRE market in 2026 features multifamily vacancy at {data['stats']['multifamily_vacancy']}, industrial vacancy at {data['stats']['industrial_vacancy']}, rent growth of {data['stats']['rent_growth']}, and job growth of {data['stats']['job_growth']}. Key economic drivers include {data['stats']['major_employers']}."
        },
        {
            "q": f"What are cap rates in {city['city']} for commercial real estate?",
            "a": f"As of 2026, {city['city']} cap rates range from {data['stats']['multifamily_cap_rate']} for multifamily to {data['stats']['industrial_cap_rate']} for industrial, {data['stats']['office_cap_rate']} for office, and {data['stats']['retail_cap_rate']} for retail properties."
        },
        {
            "q": f"What are the best submarkets for CRE investment in {city['city']}?",
            "a": f"Top investment submarkets in {city['city']} include {data['stats']['top_submarkets']}. Each submarket offers distinct opportunities based on property type, tenant demand, and growth trajectory."
        },
        {
            "q": f"How is the multifamily market performing in {city['city']}?",
            "a": f"The {city['city']} multifamily market has vacancy at {data['stats']['multifamily_vacancy']} with {data['stats']['rent_growth']} rent growth and median asking rents of {data['stats']['median_asking_rent']}. Cap rates range from {data['stats']['multifamily_cap_rate']}."
        },
        {
            "q": f"Is {city['city']} a good market for commercial real estate investment?",
            "a": f"{city['city']} offers compelling CRE investment opportunities with {data['stats']['job_growth']} job growth, {data['stats']['population_growth']} population growth, and diverse demand from {data['stats']['major_employers']}. The market features competitive financing availability and institutional-quality assets across all property types."
        },
    ]


def build_loan_guide_faqs(city, loan, data, loan_key):
    """Generate FAQs for a city × loan type guide."""
    leverage = loan["key_features"].get("ltv") or loan["key_features"].get("ltc", "varies")
    leverage_label = "LTC" if "ltc" in loan["key_features"] else "LTV"
    return [
        {
            "q": f"What are {loan['name'].lower()} rates in {city['city']} in 2026?",
            "a": f"{loan['name']} in {city['city']} are currently pricing at {loan['key_features']['rates']} with terms of {loan['key_features']['term']} and maximum {leverage_label} of {leverage}. Rates vary based on property type, leverage, and borrower experience."
        },
        {
            "q": f"How do I qualify for a {loan['short_name'].lower()} loan in {city['city']}?",
            "a": f"Qualifying for {loan['name'].lower()} in {city['city']} requires borrower experience with similar assets, net worth generally equal to the loan amount, liquid reserves of 6-12 months debt service, and a property that meets lender criteria for the {city['city']} market."
        },
        {
            "q": f"Which lenders offer {loan['name'].lower()} in {city['city']}?",
            "a": f"Capital sources for {loan['name'].lower()} in {city['city']} include {', '.join(loan['lender_sources'][:4])}. Working with a commercial mortgage broker ensures access to the broadest range of competitive options."
        },
        {
            "q": f"How long does it take to close a {loan['short_name'].lower()} loan in {city['city']}?",
            "a": f"{CLOSE_TIME_PHRASES.get(loan_key, 'Commercial loans typically close in 45-90 days')} in the {city['city']} market, depending on deal complexity, lender requirements, and property condition."
        },
    ]


def build_property_guide_faqs(city, prop, data, prop_key):
    """Generate FAQs for a city × property type guide."""
    vacancy_key = f"{prop_key}_vacancy"
    cap_key = f"{prop_key}_cap_rate"
    cap_low = float(data["stats"][cap_key].split("-")[0].replace("%", "").strip())
    cap_desc = "the market's premium fundamentals" if cap_low < 5.5 else "attractive yields relative to coastal gateway markets"
    return [
        {
            "q": f"What are {prop['name'].lower()} cap rates in {city['city']}?",
            "a": f"{prop['name']} cap rates in {city['city']} range from {data['stats'][cap_key]} as of 2026, reflecting {cap_desc}."
        },
        {
            "q": f"How do I finance a {prop['name'].lower()} property in {city['city']}?",
            "a": f"{prop['name']} properties in {city['city']} can be financed through {', '.join(prop['financing_options'][:4])}. The optimal structure depends on your business plan, property condition, and target hold period."
        },
        {
            "q": f"What is the {prop['name'].lower()} vacancy rate in {city['city']}?",
            "a": f"The {city['city']} {prop['name'].lower()} vacancy rate is {data['stats'][vacancy_key]} as of 2026, with {data['stats']['rent_growth']} rent growth across the metro. The market's {data['stats']['job_growth']} job growth supports continued demand."
        },
        {
            "q": f"What are the best {prop['name'].lower()} submarkets in {city['city']}?",
            "a": f"Top {prop['name'].lower()} investment submarkets in {city['city']} include {data['stats']['top_submarkets']}. Each offers distinct opportunities based on tenant mix, supply dynamics, and growth trajectory."
        },
        {
            "q": f"Is {city['city']} a good market for {prop['name'].lower()} investment?",
            "a": f"{city['city']} offers compelling {prop['name'].lower()} investment opportunities with {data['stats'][vacancy_key]} vacancy, {data['stats'][cap_key]} cap rates, and demand driven by {data['stats']['major_employers']}."
        },
    ]


def main():
    print("\n=== Generating Programmatic Blog Articles ===")

    # ── Load data ──────────────────────────────────────────────────────
    cities_list = load_json("cities.json")
    loan_types = load_json("loan_types.json")
    property_types = load_json("property_types.json")
    city_data = load_json("article_city_data.json")

    # LA pilot (2026-07-17): same JSON-keyed deepdive pattern as
    # la_financing_deepdive.json / la_property_deepdive.json, for the
    # _generated blog guide templates (city_loan_guide.j2, city_property_guide.j2,
    # city_market_report.j2). These guides are cross-product mail-merge output
    # rewritten every run, so hand-editing articles.json directly would silently
    # revert -- extending the .j2 templates with an LA-only block is durable.
    blog_la_loan_deepdive = load_json("blog_la_loan_deepdive.json")
    blog_la_property_deepdive = load_json("blog_la_property_deepdive.json")
    blog_la_market_report_deepdive = load_json("blog_la_market_report_deepdive.json")

    # Build lookup dicts
    city_by_slug = {c["slug"]: c for c in cities_list}
    loan_by_slug = {l["slug"]: l for l in loan_types}
    prop_by_slug = {p["slug"]: p for p in property_types}

    # ── Load existing articles ─────────────────────────────────────────
    articles_path = DATA_DIR / "articles.json"
    with open(articles_path, "r", encoding="utf-8") as f:
        existing_articles = json.load(f)

    # Separate hand-written from previously generated
    hand_written = [a for a in existing_articles if not a.get("_generated")]
    print(f"  Found {len(hand_written)} hand-written articles (preserved)")

    # Dates must never be in the future: staggered schedules across thousands
    # of combos otherwise extend years out, and the blog index (sorted by date
    # desc) leads with them while current posts get buried. Keep the date an
    # article already has if it's plausible; cap everything else at today.
    today_iso = pacific_today().isoformat()
    existing_dates = {a.get("slug"): a.get("date") for a in existing_articles}

    def resolve_date(slug, computed):
        prev = existing_dates.get(slug)
        if prev and prev <= today_iso:
            return prev
        return min(computed, today_iso)

    # seo_title/seo_description are hand-curated CTR overrides (see the
    # durable-title playbook). This dict rebuilds every _generated article
    # from scratch each run, so any override must be carried forward
    # explicitly or it silently reverts to the generic fallback title.
    existing_seo_overrides = {
        a.get("slug"): {k: a[k] for k in ("seo_title", "seo_description") if a.get(k)}
        for a in existing_articles
        if a.get("seo_title") or a.get("seo_description")
    }

    def carry_seo_overrides(slug, article):
        overrides = existing_seo_overrides.get(slug)
        if overrides:
            article.update(overrides)
        return article

    # ── Setup Jinja2 for content templates ────────────────────────────
    env = Environment(
        loader=FileSystemLoader(str(CONTENT_TEMPLATE_DIR)),
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
    )

    generated_articles = []

    # ── Type A: City Market Reports (15) ─────────────────────────────
    print("\n  --- Type A: City Market Reports ---")
    type_a_dates = stagger_dates("2026-01-05", len(MARKET_REPORT_CITIES), 4)

    for i, city_slug in enumerate(MARKET_REPORT_CITIES):
        city = city_by_slug[city_slug]
        data = city_data[city_slug]

        tpl = env.get_template("city_market_report.j2")
        city = link_city(city)
        content = tpl.render(city=city, data=data, blog_la_deepdive=blog_la_market_report_deepdive.get(city_slug))

        article = {
            "slug": f"cre-market-report-{city_slug}-2026",
            "title": f"Commercial Real Estate Market Report: {city['city']} 2026",
            # CTR-optimized SEO title/description (overrides the default
            # "{title} | Commercial Lending Solutions" pattern in generate.py).
            "seo_title": f"{city['city']} Commercial Real Estate Market 2026 | Cap Rates",
            "seo_description": f"{city['city']} commercial real estate market 2026: cap rates, rent & vacancy trends by property type, and the financing outlook for office, multifamily & industrial.",
            "category": "Market Insights",
            "author": "Trevor Damyan",
            "date": resolve_date(f"cre-market-report-{city_slug}-2026", type_a_dates[i]),
            "excerpt": f"A comprehensive analysis of the {city['city']} commercial real estate market in 2026, covering multifamily, industrial, office, and retail sectors with key metrics, financing trends, and investment outlook.",
            "tags": [
                "market report",
                city["city"].lower(),
                "CRE market",
                "commercial real estate",
                "investment",
            ],
            "image": f"market-report-{city_slug}.jpg",
            "content": content,
            "faqs": build_market_report_faqs(city, data),
            "_generated": True,
        }
        generated_articles.append(carry_seo_overrides(article["slug"], article))
        print(f"    [OK] {article['slug']}")

    # ── Type B: City × Loan Type Guides (90) ─────────────────────────
    print("\n  --- Type B: City × Loan Type Guides ---")
    type_b_dates = stagger_dates("2026-01-10", len(LOAN_GUIDE_COMBOS), 1)

    for i, (loan_slug, loan_key, city_slug) in enumerate(LOAN_GUIDE_COMBOS):
        city = city_by_slug[city_slug]
        loan = loan_by_slug[loan_slug]
        data = city_data[city_slug]

        tpl = env.get_template("city_loan_guide.j2")
        content = tpl.render(city=link_city(city), loan=loan, data=data, loan_key=loan_key, blog_la_deepdive=blog_la_loan_deepdive.get(loan_key))

        article = {
            "slug": f"{loan_slug}-{city_slug}-guide",
            "title": f"{loan['name']} in {city['city']}: What Borrowers Need to Know",
            "category": "Educational",
            "author": "Trevor Damyan",
            "date": resolve_date(f"{loan_slug}-{city_slug}-guide", type_b_dates[i]),
            "excerpt": f"Everything you need to know about {loan['name'].lower()} in {city['city']}, including current rates, qualification requirements, capital sources, and market-specific strategies for commercial real estate borrowers.",
            "tags": [
                loan["name"].lower(),
                city["city"].lower(),
                "CRE financing",
                "commercial loans",
            ],
            "image": f"{loan_key}-loans-{city_slug}.jpg",
            "content": content,
            "faqs": build_loan_guide_faqs(city, loan, data, loan_key),
            "_generated": True,
        }
        generated_articles.append(carry_seo_overrides(article["slug"], article))
        print(f"    [OK] {article['slug']}")

    # ── Type C: City × Property Type Guides (90) ─────────────────────
    print("\n  --- Type C: City × Property Type Guides ---")
    type_c_dates = stagger_dates("2026-01-15", len(PROPERTY_GUIDE_COMBOS), 1)

    for i, (prop_slug, city_slug) in enumerate(PROPERTY_GUIDE_COMBOS):
        city = city_by_slug[city_slug]
        prop = prop_by_slug[prop_slug]
        data = city_data[city_slug]

        prop_key = PROP_STATS_KEY[prop_slug]
        tpl = env.get_template("city_property_guide.j2")
        content = tpl.render(city=link_city(city), prop=prop, data=data, prop_key=prop_key, blog_la_deepdive=blog_la_property_deepdive.get(prop_key))

        article = {
            "slug": f"{prop_slug}-investing-{city_slug}-guide",
            "title": f"{prop['name']} Investing in {city['city']}: A Complete Guide",
            "category": "Market Insights",
            "author": "Trevor Damyan",
            "date": resolve_date(f"{prop_slug}-investing-{city_slug}-guide", type_c_dates[i]),
            "excerpt": f"A comprehensive guide to {prop['name'].lower()} investing in {city['city']}, covering market metrics, property subtypes, financing options, top submarkets, and the investment thesis for 2026.",
            "tags": [
                prop["name"].lower(),
                city["city"].lower(),
                "CRE investment",
                "commercial real estate",
            ],
            "image": f"{prop_slug}-{city_slug}.jpg",
            "content": content,
            "faqs": build_property_guide_faqs(city, prop, data, prop_key),
            "_generated": True,
        }
        generated_articles.append(carry_seo_overrides(article["slug"], article))
        print(f"    [OK] {article['slug']}")

    # ── Merge and write ──────────────────────────────────────────────
    all_articles = hand_written + generated_articles
    print(f"\n  Total articles: {len(all_articles)} ({len(hand_written)} hand-written + {len(generated_articles)} generated)")

    with open(articles_path, "w", encoding="utf-8") as f:
        json.dump(all_articles, f, indent=2, ensure_ascii=False)

    print(f"  [OK] Written to {articles_path}")
    print("=== Article Generation Complete ===\n")

    return len(generated_articles)


if __name__ == "__main__":
    main()
