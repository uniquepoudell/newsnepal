"""Hub page "Nepal money today": one place that links every money page the site builds.

Reads rates.json from a built site folder (after scripts/build.py, share_card.py, weekly.py, topics.py and
digest.py) and writes:
  money.html, money.ne.html   today's Nepal Rastra Bank rupee rates for the 7 corridor currencies (each linking to
                              its "<code>-to-npr" page), then links to the full rates table, past rates, today's
                              digest, this week, money news topics, the GorkhaPay transfer comparison and our
                              checklists
and adds both pages to sitemap.xml. It also puts a small "Nepal money today" box at the top of the home page's
sidebar (index.html, index.ne.html): today's NRB buying rates, each linking to its corridor page, and links to the
hub and the 60-second digest, so the money pages are one tap from the home page. The box is replaced, never
duplicated, if the step runs twice.

Why: the site has many useful money pages (rates, corridor pages, digest, week, topics) that readers and search
engines mostly reach only through the sitemap. Idea from Hamro Patro's one-screen "utilities" hub (competitors.md,
2026-12-06); no content or design copied. A link is written only when its page exists, so nothing points at a
missing page. Rates are Nepal Rastra Bank only, never market rates (same rule as the digest). Runs as its own
workflow step so it never needs changes to build.py (another open PR is changing it).

Run: python scripts/hub.py --out public
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402
from build import esc, page_file, page_shell, _rs, NRB_FOREX_PAGE  # noqa: E402
from digest import pick_rates  # noqa: E402

PAGE = "money"

TEXT = {
    "en": {
        "title": "Nepal money today: NRB rupee rates, remittance and money news",
        "desc": "Everything about Nepal money in one place: today's Nepal Rastra Bank rupee rates for the Australian "
                "dollar, US dollar, Gulf currencies, ringgit and won, past rates, and the latest NEPSE, NRB, "
                "remittance, IPO and gold news.",
        "h1": "Nepal money today",
        "intro": "Today's official rupee rates and every money page on News Nepal, in one place. Tap a currency for "
                 "its amounts table and recent days.",
        "rates_h": "Rupee rates today (Nepal Rastra Bank, buying)",
        "rates_date": "NRB rates for {date}.",
        "rates_none": "Nepal Rastra Bank rates are not available in this update. See the rates page for the latest.",
        "per": "{unit} {code}",
        "tools_h": "Rates and tools",
        "rates": "All NRB exchange rates and converter",
        "rates-archive": "Past exchange rates, day by day",
        "compare": "Compare money transfer services from Australia (GorkhaPay, our sister site)",
        "read_h": "Read",
        "digest": "Today in 60 seconds: rates and top stories",
        "week": "This week in Nepal money",
        "topics_h": "Money news by topic",
        "topics": "All topics",
        "fine": "News and information only, not financial or investment advice. Crypto trading is not legal in Nepal.",
        "official": "Official rates: Nepal Rastra Bank",
        "box_h": "Nepal money today",
        "box_rates": "NRB buying rate, {date}",
        "box_hub": "All money pages",
        "box_digest": "Today in 60 seconds",
    },
    "ne": {
        "title": "आजको नेपाल पैसा: राष्ट्र बैंक विनिमय दर, रेमिट्यान्स र अर्थ समाचार",
        "desc": "नेपालको पैसाबारे सबै एकै ठाउँमा: अस्ट्रेलियाली डलर, अमेरिकी डलर, खाडीका मुद्रा, रिंगिट र वनको आजको "
                "नेपाल राष्ट्र बैंक दर, पुराना दर, र नेप्से, राष्ट्र बैंक, रेमिट्यान्स, आईपीओ र सुनका ताजा समाचार।",
        "h1": "आजको नेपाल पैसा",
        "intro": "आजको आधिकारिक रुपैयाँ दर र News Nepal का सबै पैसासम्बन्धी पेज एकै ठाउँमा। रकम तालिका र पछिल्ला "
                 "दिनका दर हेर्न मुद्रामा थिच्नुहोस्।",
        "rates_h": "आजको रुपैयाँ दर (नेपाल राष्ट्र बैंक, खरिद)",
        "rates_date": "{date} को राष्ट्र बैंक दर।",
        "rates_none": "यो अपडेटमा राष्ट्र बैंकको दर उपलब्ध छैन। ताजा दरका लागि दर पेज हेर्नुहोस्।",
        "per": "{unit} {code}",
        "tools_h": "दर र उपकरण",
        "rates": "राष्ट्र बैंकका सबै विनिमय दर र कन्भर्टर",
        "rates-archive": "दिनअनुसार पुराना विनिमय दर",
        "compare": "अस्ट्रेलियाबाट पैसा पठाउने सेवाहरूको तुलना (GorkhaPay, हाम्रो सहयोगी साइट)",
        "read_h": "पढ्नुहोस्",
        "digest": "आज ६० सेकेन्डमा: दर र मुख्य समाचार",
        "week": "यो हप्ता नेपालको पैसा",
        "topics_h": "विषय अनुसार अर्थ समाचार",
        "topics": "सबै विषय",
        "fine": "समाचार र जानकारी मात्र, वित्तीय वा लगानी सल्लाह होइन। नेपालमा क्रिप्टो कारोबार कानुनी छैन।",
        "official": "आधिकारिक दर: नेपाल राष्ट्र बैंक",
        "box_h": "आजको नेपाल पैसा",
        "box_rates": "राष्ट्र बैंक खरिद दर, {date}",
        "box_hub": "पैसासम्बन्धी सबै पेज",
        "box_digest": "आज ६० सेकेन्डमा",
    },
}

BOX_START, BOX_END = "<!-- money-today -->", "<!-- /money-today -->"

# Money topics only (topics.py ids); Bitcoin and student visa are left out of a rupee page on purpose.
MONEY_TOPICS = [
    ("nepse", "NEPSE and the share market", "नेप्से र शेयर बजार"),
    ("nrb", "Nepal Rastra Bank (NRB)", "नेपाल राष्ट्र बैंक"),
    ("remittance", "Remittance", "रेमिट्यान्स"),
    ("ipo", "IPOs", "आईपीओ"),
    ("gold", "Gold and silver prices", "सुनचाँदीको भाउ"),
]


def _load(out: Path, name: str) -> dict:
    try:
        return json.loads((out / name).read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def _link(out: Path, base: str, lang: str, label: str) -> str:
    href = page_file(base, lang)
    return f'<li><a href="{href}">{esc(label)}</a></li>' if (out / href).exists() else ""


def body(out: Path, cfg: dict, rates: list[dict], rates_date: str, lang: str) -> str:
    x = TEXT[lang]
    parts = [f'<h1>{x["h1"]}</h1><p>{x["intro"]}</p>', f'<h2>{x["rates_h"]}</h2>']
    if rates:
        rows = []
        for r in rates:
            country = r["country_ne"] if lang == "ne" else r["country"]
            href = page_file(build.corridor_page(r["code"]), lang)
            name = (f'<a href="{href}">{esc(country)}</a>' if (out / href).exists() else esc(country))
            rows.append(f'<tr><td>{name}</td><td>{esc(x["per"].format(unit=r["unit"], code=r["code"]))}</td>'
                        f'<td><b>Rs {_rs(r["buy"])}</b></td></tr>')
        parts.append(f'<table class="rates-table">{"".join(rows)}</table>')
        if rates_date:
            parts.append(f'<p class="muted small">{esc(x["rates_date"].format(date=rates_date))} '
                         f'<a href="{NRB_FOREX_PAGE}" rel="noopener">{x["official"]}</a></p>')
    else:
        parts.append(f'<p class="muted">{x["rates_none"]}</p>')

    tools = _link(out, "rates", lang, x["rates"]) + _link(out, "rates-archive", lang, x["rates-archive"])
    gp = ((cfg.get("rates_page") or {}).get("remittance_compare_url") or "").strip()
    if gp.startswith("https://"):
        tools += f'<li><a href="{esc(gp)}" rel="noopener">{x["compare"]}</a></li>'
    if tools:
        parts.append(f'<h2>{x["tools_h"]}</h2><ul>{tools}</ul>')

    read = _link(out, "digest", lang, x["digest"]) + _link(out, "week", lang, x["week"])
    if read:
        parts.append(f'<h2>{x["read_h"]}</h2><ul>{read}</ul>')

    topics = "".join(_link(out, f"topic-{tid}", lang, ne if lang == "ne" else en) for tid, en, ne in MONEY_TOPICS)
    topics += _link(out, "topics", lang, x["topics"])
    if topics:
        parts.append(f'<h2>{x["topics_h"]}</h2><ul>{topics}</ul>')

    parts.append(build.product_box(cfg, lang))
    parts.append(f'<p class="muted small">{x["fine"]}</p>')
    return f'<main id="main" class="wrap prose rates-page">{"".join(parts)}</main>'


def render(out: Path, cfg: dict, rates: list[dict], rates_date: str, lang: str) -> str:
    x, s = TEXT[lang], cfg["site"]
    return page_shell(cfg, lang, PAGE, f'{x["title"]} | {s["title"]}', body(out, cfg, rates, rates_date, lang),
                      description=x["desc"], nav_as="rates")


def home_box(out: Path, rates: list[dict], rates_date: str, lang: str) -> str:
    """Sidebar box for the home page. Rates only from NRB (empty list hides the rate lines)."""
    x = TEXT[lang]
    parts = [f'<h3>{x["box_h"]}</h3>']
    if rates:
        rows = []
        for r in rates:
            href = page_file(build.corridor_page(r["code"]), lang)
            label = esc(x["per"].format(unit=r["unit"], code=r["code"]))
            label = f'<a href="{href}">{label}</a>' if (out / href).exists() else label
            rows.append(f'<li>{label}: <b>Rs {_rs(r["buy"])}</b></li>')
        parts.append(f'<ul class="links">{"".join(rows)}</ul>')
        if rates_date:
            parts.append(f'<p class="fine">{esc(x["box_rates"].format(date=rates_date))}</p>')
    links = [f'<a href="{page_file(PAGE, lang)}">{x["box_hub"]} →</a>']
    if (out / page_file("digest", lang)).exists():
        links.append(f'<a href="{page_file("digest", lang)}">{x["box_digest"]} →</a>')
    parts.append(f'<p>{" · ".join(links)}</p>')
    return f'{BOX_START}<section class="box money-today">{"".join(parts)}</section>{BOX_END}'


def add_home_box(out: Path, rates: list[dict], rates_date: str) -> int:
    """Put the box first in the home page sidebar. Returns how many home pages got it."""
    done = 0
    for lang in build.LANGS:
        f = out / page_file("index", lang)
        if not f.exists():
            continue
        html = f.read_text("utf-8")
        if BOX_START in html and BOX_END in html:
            a = html.index(BOX_START)
            html = html[:a] + html[html.index(BOX_END) + len(BOX_END):]
        tag = '<aside class="side">'
        if tag not in html:
            continue
        html = html.replace(tag, tag + home_box(out, rates, rates_date, lang), 1)
        f.write_text(html, "utf-8")
        done += 1
    return done


def _add_to_sitemap(out: Path, base: str, pages: list[str]) -> int:
    sm = out / "sitemap.xml"
    if not base or not sm.exists():
        return 0
    text = sm.read_text("utf-8")
    if "</urlset>" not in text:
        return 0
    new = [p for p in pages if f"/{p}</loc>" not in text]
    urls = "".join(f"<url><loc>{esc(base + '/' + p)}</loc></url>" for p in new)
    sm.write_text(text.replace("</urlset>", urls + "</urlset>"), "utf-8")
    return len(new)


def make(out: Path, cfg: dict) -> dict:
    data = _load(out, "rates.json").get("rates", [])
    rates = pick_rates(data)
    rates_date = next((str(r.get("date", ""))[:10] for r in data if r.get("src") == "nrb" and r.get("date")),
                      "") if rates else ""
    pages = []
    for lang in build.LANGS:
        name = page_file(PAGE, lang)
        (out / name).write_text(render(out, cfg, rates, rates_date, lang), "utf-8")
        pages.append(name)
    added = _add_to_sitemap(out, cfg["site"].get("base_url", "").rstrip("/"), pages)
    home = add_home_box(out, rates, rates_date)
    print(f"  hub: {len(rates)} NRB rates ({rates_date or 'none'}), {len(pages)} pages, {added} sitemap entries "
          f"added, home box on {home} pages")
    return {"rates": rates, "rates_date": rates_date, "pages": pages, "home": home}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--out", default=str(ROOT / "public"))
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text("utf-8"))
    if os.environ.get("SITE_BASE_URL"):
        cfg["site"]["base_url"] = os.environ["SITE_BASE_URL"]
    make(Path(args.out), cfg)


if __name__ == "__main__":
    main()
