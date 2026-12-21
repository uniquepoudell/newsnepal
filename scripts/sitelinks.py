"""Footer "Explore" links and social-share picture tags, applied to the finished site folder.

Runs after share_card.py, weekly.py, topics.py and digest.py (so their pages exist) and before pwa.py. For every
HTML page, once:
  - adds an "Explore" line to the footer linking to the pages that only the sitemap reached so far: the Nepal money
    today hub (money.html), this week in
    Nepal money (week.html), topics (topics.html), today's digest (digest.html), the rates archive and the
    advertise page (advertise.html). English
    pages link to English pages and Nepali pages (*.ne.html) to Nepali ones; a link is added only when its page
    exists, so nothing ever points at a missing page.
  - adds Open Graph / Twitter tags that build.py does not write yet: og:site_name, og:url, og:locale and, when the
    daily share card exists, og:image + twitter:card, so a link pasted into Facebook, Viber or WhatsApp shows a
    picture. Tags a page already has are left alone. og:url and og:image need the site's full address
    (SITE_BASE_URL); without it only the relative-safe tags are added.
  - on the home pages (index.html, index.ne.html) only, when SITE_BASE_URL is set and the page has no WebSite
    structured data yet: schema.org WebSite + Organization JSON-LD (site name, address, language, logo), which
    helps Google show the site name and logo in results. No SearchAction: the site search is in-page only.

Runs as its own workflow step so it never needs changes to build.py (another open PR is changing it).

Run: python scripts/sitelinks.py --out public
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from pathlib import Path

MARK = "<!-- sitelinks -->"   # marks a page already done, so running twice changes nothing
SITE_NAME = "News Nepal"
SHARE_IMAGE = "share/today.png"

LINKS = [  # (page base name, English label, Nepali label)
    ("money", "Nepal money today", "आजको नेपाल पैसा"),
    ("week", "This week in Nepal money", "यो हप्ता नेपालको पैसा"),
    ("topics", "Topics", "विषयहरू"),
    ("digest", "Today in 60 seconds", "आज ६० सेकेन्डमा"),
    ("rates-archive", "Past exchange rates", "पुराना विनिमय दर"),
    ("advertise", "Advertise", "विज्ञापन"),
]
LABEL = {"en": "Explore", "ne": "थप हेर्नुहोस्"}

NAV_STYLE = ("margin:10px 0 0;display:flex;flex-wrap:wrap;gap:6px 16px;align-items:baseline;"
             "font-size:.92em")


def page_lang(rel: str) -> str:
    return "ne" if rel.endswith(".ne.html") else "en"


def page_base(rel: str) -> str:
    name = rel[: -len(".ne.html")] if rel.endswith(".ne.html") else rel[: -len(".html")]
    return name


def target(base: str, lang: str) -> str:
    return f"{base}.html" if lang == "en" else f"{base}.ne.html"


def explore_html(out: Path, rel: str) -> str:
    """The footer line for one page, or "" when there is nothing (else) to link to."""
    if "/" in rel:   # pages in sub-folders (share/) are tools for the owner, not reader pages
        return ""
    lang, here = page_lang(rel), page_base(rel)
    items = []
    for base, en, ne in LINKS:
        href = target(base, lang)
        if base == here or not (out / href).exists():
            continue
        items.append(f'<a href="{href}">{html.escape(ne if lang == "ne" else en)}</a>')
    if not items:
        return ""
    return (f'<nav class="foot-explore" aria-label="{LABEL[lang]}" style="{NAV_STYLE}">'
            f'<strong>{LABEL[lang]}:</strong> {"".join(items)}</nav>')


def has_meta(head: str, key: str) -> bool:
    return re.search(r'<meta[^>]+(?:property|name)=["\']' + re.escape(key) + r'["\']', head, re.I) is not None


def meta_tags(out: Path, rel: str, head: str, base_url: str) -> str:
    lang = page_lang(rel)
    tags = []

    def add(attr: str, key: str, value: str) -> None:
        if not has_meta(head, key):
            tags.append(f'<meta {attr}="{key}" content="{html.escape(value, quote=True)}">')

    add("property", "og:site_name", SITE_NAME)
    add("property", "og:locale", "ne_NP" if lang == "ne" else "en_US")
    if base_url:
        add("property", "og:url", f"{base_url}/{rel}")
        if (out / SHARE_IMAGE).exists():
            img = f"{base_url}/{SHARE_IMAGE}"
            add("property", "og:image", img)
            add("property", "og:image:width", "1080")
            add("property", "og:image:height", "1080")
            add("property", "og:image:alt", "Today in Nepal money: NRB exchange rates and top headlines"
                if lang == "en" else "आज नेपालको पैसा: नेपाल राष्ट्र बैंकका विनिमय दर र मुख्य समाचार")
            add("name", "twitter:card", "summary")
            add("name", "twitter:image", img)
    if not has_meta(head, "twitter:card") and not any("twitter:card" in t for t in tags):
        tags.append('<meta name="twitter:card" content="summary">')
    return "".join(tags)


HOME_PAGES = {"index.html": "en", "index.ne.html": "ne"}
LOGO = "logo-mark.svg"


def website_ld(out: Path, rel: str, head: str, base_url: str) -> str:
    """WebSite + Organization JSON-LD for a home page, or "" (other pages, no base URL, or already present)."""
    lang = HOME_PAGES.get(rel)
    if not lang or not base_url or re.search(r'"@type"\s*:\s*"WebSite"', head):
        return ""
    org = {"@type": "Organization", "@id": f"{base_url}/#org", "name": SITE_NAME, "url": f"{base_url}/"}
    if (out / LOGO).exists():
        org["logo"] = f"{base_url}/{LOGO}"
    site = {"@type": "WebSite", "@id": f"{base_url}/#website", "name": SITE_NAME,
            "url": f"{base_url}/{'' if lang == 'en' else rel}", "inLanguage": "ne" if lang == "ne" else "en",
            "publisher": {"@id": f"{base_url}/#org"}}
    data = json.dumps({"@context": "https://schema.org", "@graph": [site, org]}, ensure_ascii=False)
    data = data.replace("</", "<\\/")   # never close the script tag early
    return f'<script type="application/ld+json">{data}</script>'


def add_to_page(page: str, out: Path, rel: str, base_url: str) -> str:
    if MARK in page:
        return page
    low = page.lower()
    head_end = low.find("</head>")
    if head_end < 0:
        return page
    tags = meta_tags(out, rel, page[:head_end], base_url) + website_ld(out, rel, page[:head_end], base_url)
    page = page[:head_end] + MARK + tags + page[head_end:]
    nav = explore_html(out, rel)
    if nav:
        foot_end = page.lower().rfind("</footer>")
        if foot_end >= 0:
            # Inside the footer's last text column when the page uses the site shell, else just before </footer>.
            col_end = page.rfind("</div>\n  </div>\n</footer>")
            at = col_end if col_end >= 0 else foot_end
            page = page[:at] + nav + page[at:]
    return page


def run(out: Path, base_url: str = "") -> dict:
    base_url = base_url.rstrip("/")
    pages = changed = linked = 0
    for p in sorted(out.rglob("*.html")):
        rel = p.relative_to(out).as_posix()
        pages += 1
        before = p.read_text("utf-8")
        after = add_to_page(before, out, rel, base_url)
        if after != before:
            p.write_text(after, "utf-8")
            changed += 1
            linked += 'class="foot-explore"' in after
    return {"pages": pages, "changed": changed, "linked": linked}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="public")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if not out.is_dir():
        print(f"sitelinks: {out} is not a folder", file=sys.stderr)
        return 1
    r = run(out, os.environ.get("SITE_BASE_URL", ""))
    print(f"sitelinks: {r['pages']} pages, {r['changed']} changed, {r['linked']} with footer links, "
          f"share image {'yes' if (out / SHARE_IMAGE).exists() else 'no'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
