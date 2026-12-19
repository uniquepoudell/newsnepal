"""Daily email digest, ready to switch on: "Today in Nepal money" as a page and an RSS-to-email feed.

Reads items.json and rates.json from a built site folder (after scripts/build.py) and writes:
  digest.html, digest.ne.html   today's short digest: NRB buying rates for the currencies Nepalis abroad send
                                home from, the top Nepal money stories and a few crypto stories of the last
                                24 hours (link out with publisher credit), and a "get this by email" button
                                that only shows once the owner sets NEWSLETTER_SIGNUP_URL
  digest.xml                    an RSS feed with one item per Nepal day (English), email-friendly HTML in
                                each item. Buttondown, MailerLite and Beehiiv can send a new feed item to
                                subscribers by themselves ("RSS-to-email"), so no email code or key lives here.

A day's item appears from DIGEST_HOUR (Nepal time) so the email goes out once, in the morning, with a full
day of news; before that hour the feed still holds yesterday's item. The feed keeps the last KEEP_DAYS items
by reading the live digest.xml when SITE_BASE_URL is set. Only rates Nepal Rastra Bank published are shown.

Runs as its own workflow step so it never needs changes to build.py.

Run: python scripts/digest.py --out public
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, time, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402  (page shell and helpers shared with the main site)
from build import esc, page_file, page_shell, _rs, NEPAL_TZ, NRB_FOREX_PAGE  # noqa: E402
from share_card import CODES  # noqa: E402

DIGEST_HOUR = 6        # Nepal time; a day's feed item appears from this hour
KEEP_DAYS = 14
N_NEPAL, N_CRYPTO = 8, 3

TEXT = {
    "en": {
        "title": "Today in Nepal money: rupee rates and top stories in 60 seconds",
        "desc": "A one-minute daily digest: Nepal Rastra Bank rupee rates for the Australian dollar, US dollar, Gulf "
                "currencies, ringgit and won, plus the top Nepal money and crypto stories of the last 24 hours.",
        "h1": "Today in Nepal money",
        "sub": "{date} · read in 60 seconds",
        "rates_h": "Rupee rates (Nepal Rastra Bank, buying)",
        "rates_none": "Nepal Rastra Bank has not published rates for today yet.",
        "rates_date": "NRB rates for {date}.",
        "nepal_h": "Top Nepal money stories",
        "crypto_h": "Crypto and world markets",
        "none": "No new stories in the last 24 hours.",
        "by": "from",
        "signup_h": "Get this by email every morning",
        "signup_p": "One short email a day. Free, and you can unsubscribe any time.",
        "signup_btn": "Sign up",
        "feed": "RSS feed of this digest",
        "rates_link": "All NRB rates",
        "week_link": "This week",
        "topics_link": "News by topic",
        "fine": "News and information only, not financial or investment advice. Crypto trading is not legal in Nepal.",
        "official": "Official rates: Nepal Rastra Bank",
        "feed_title": "News Nepal: Today in Nepal money",
        "feed_item": "Today in Nepal money, {date}",
        "read_site": "Read on the website",
        "forward": "Know someone who sends money home or follows NEPSE? Forward this email to them.",
        "forwarded_signup": "Got this from a friend? <a href=\"{url}\">Get it free every morning</a>.",
        "forwarded_page": "Got this from a friend? Today's digest is always at <a href=\"{url}\">{url}</a>.",
    },
    "ne": {
        "title": "आजको नेपाल पैसा: रुपैयाँको दर र मुख्य समाचार ६० सेकेन्डमा",
        "desc": "एक मिनेटको दैनिक सार: अस्ट्रेलियाली डलर, अमेरिकी डलर, खाडीका मुद्रा, रिंगिट र वनको नेपाल राष्ट्र बैंक "
                "दर, र पछिल्लो २४ घण्टाका मुख्य नेपाल अर्थ र क्रिप्टो समाचार।",
        "h1": "आजको नेपाल पैसा",
        "sub": "{date} · ६० सेकेन्डमा पढ्नुहोस्",
        "rates_h": "रुपैयाँको दर (नेपाल राष्ट्र बैंक, खरिद)",
        "rates_none": "नेपाल राष्ट्र बैंकले आजको दर अझै प्रकाशित गरेको छैन।",
        "rates_date": "{date} को राष्ट्र बैंक दर।",
        "nepal_h": "नेपाल अर्थका मुख्य समाचार",
        "crypto_h": "क्रिप्टो र विश्व बजार",
        "none": "पछिल्लो २४ घण्टामा नयाँ समाचार छैन।",
        "by": "स्रोत:",
        "signup_h": "हरेक बिहान इमेलमा पाउनुहोस्",
        "signup_p": "दिनको एउटा छोटो इमेल। निःशुल्क, जुनसुकै बेला बन्द गर्न सकिन्छ।",
        "signup_btn": "साइन अप",
        "feed": "यो सारको RSS फिड",
        "rates_link": "सबै राष्ट्र बैंक दर",
        "week_link": "यो हप्ता",
        "topics_link": "विषय अनुसार समाचार",
        "fine": "समाचार र जानकारी मात्र, वित्तीय वा लगानी सल्लाह होइन। नेपालमा क्रिप्टो कारोबार कानुनी छैन।",
        "official": "आधिकारिक दर: नेपाल राष्ट्र बैंक",
    },
}


def _load(out: Path, name: str) -> dict:
    try:
        return json.loads((out / name).read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def digest_date(now: datetime):
    """The Nepal date whose digest is current: today from DIGEST_HOUR, otherwise yesterday."""
    local = now.astimezone(NEPAL_TZ)
    d = local.date()
    return d if local.hour >= DIGEST_HOUR else d - timedelta(days=1)


def pick_rates(rates: list[dict]) -> list[dict]:
    """Corridor currencies from Nepal Rastra Bank only, in the share card's order. Never market rates."""
    by = {str(r.get("code", "")).upper(): r for r in rates
          if r.get("buy") and str(r.get("src", "nrb")) == "nrb"}
    rows = []
    for code, country, country_ne in CODES:
        r = by.get(code)
        if r:
            rows.append({"code": code, "country": country, "country_ne": country_ne,
                         "unit": int(r.get("unit") or 1), "buy": float(r["buy"])})
    return rows


def pick_stories(items: list[dict], cat: str, end: datetime, n: int) -> list[dict]:
    """Stories of one category published in the 24 hours before `end`, newest first, each title once,
    at most 2 per publisher."""
    picked, seen, per_src = [], set(), {}
    pool = [i for i in items if i.get("category") == cat and i.get("link") and (i.get("title") or "").strip()]
    for it in sorted(pool, key=lambda i: i.get("published") or "", reverse=True):
        p = build.parse_date(it.get("published"))
        if not p or not (end - timedelta(hours=24) <= p <= end):
            continue
        key = it["title"].strip().lower()
        src = it.get("source", "")
        if key in seen or per_src.get(src, 0) >= 2:
            continue
        seen.add(key)
        per_src[src] = per_src.get(src, 0) + 1
        picked.append(it)
        if len(picked) == n:
            break
    return picked


def _title(it: dict, lang: str) -> str:
    return (it.get("title_ne") if lang == "ne" else "") or it["title"]


def body_html(d: dict, lang: str, *, email: bool = False) -> str:
    """The digest itself. email=True gives plain inline-styled HTML that survives email clients."""
    x = TEXT[lang]
    tbl = ' style="border-collapse:collapse"' if email else ' class="rates-table"'
    cell = ' style="padding:2px 10px 2px 0"' if email else ""
    parts = [f'<h2>{x["rates_h"]}</h2>']
    if d["rates"]:
        rows = "".join(
            f'<tr><td{cell}>{esc(r["country_ne"] if lang == "ne" else r["country"])}</td>'
            f'<td{cell}>{r["unit"]} {esc(r["code"])}</td><td{cell}><b>Rs {_rs(r["buy"])}</b></td></tr>'
            for r in d["rates"])
        parts.append(f'<table{tbl}>{rows}</table>')
        if d.get("rates_date"):
            parts.append(f'<p class="muted small">{esc(x["rates_date"].format(date=d["rates_date"]))}</p>')
    else:
        parts.append(f'<p class="muted">{x["rates_none"]}</p>')
    for key, stories in (("nepal_h", d["nepal"]), ("crypto_h", d["crypto"])):
        parts.append(f'<h2>{x[key]}</h2>')
        if stories:
            parts.append("<ol>" + "".join(
                f'<li><a href="{esc(s["link"])}" rel="noopener">{esc(_title(s, lang))}</a>'
                f' <span class="muted small">{x["by"]} {esc(s.get("source", ""))}</span></li>' for s in stories)
                + "</ol>")
        else:
            parts.append(f'<p class="muted">{x["none"]}</p>')
    return "".join(parts)


def render(cfg: dict, d: dict, lang: str, signup_url: str) -> str:
    x = TEXT[lang]
    s = cfg["site"]
    parts = [f'<p class="crumbs"><a href="{page_file("rates", lang)}">{x["rates_link"]}</a>'
             f' · <a href="{page_file("week", lang)}">{x["week_link"]}</a>'
             f' · <a href="{page_file("topics", lang)}">{x["topics_link"]}</a></p>',
             f'<h1>{x["h1"]}</h1><p class="updated">{esc(x["sub"].format(date=d["date"].isoformat()))}</p>',
             body_html(d, lang)]
    if signup_url:
        parts.append(f'<aside class="box digest-signup"><h2>{x["signup_h"]}</h2><p>{x["signup_p"]}</p>'
                     f'<a class="btn btn-support" href="{esc(signup_url)}" rel="noopener">{x["signup_btn"]}</a></aside>')
    parts.append(f'<p class="muted small"><a href="digest.xml">{x["feed"]}</a> · '
                 f'<a href="{NRB_FOREX_PAGE}" rel="noopener">{x["official"]}</a>. {x["fine"]}</p>')
    head_feed = '<link rel="alternate" type="application/rss+xml" title="Today in Nepal money" href="digest.xml">'
    page = page_shell(cfg, lang, "digest", f'{x["title"]} | {s["title"]}',
                      f'<main id="main" class="wrap prose rates-page">{"".join(parts)}</main>',
                      description=x["desc"], nav_as="rates")
    return page.replace("</head>", head_feed + "\n</head>", 1)


def forward_html(link: str, signup: str = "") -> str:
    """'Forward this to a friend' line for the email, with a way in for whoever receives the forward."""
    x = TEXT["en"]
    back = (x["forwarded_signup"].format(url=esc(signup)) if signup
            else x["forwarded_page"].format(url=esc(link)))
    return f'<p style="border-top:1px solid #ddd;padding-top:8px">{x["forward"]} {back}</p>'


def feed_item(cfg: dict, d: dict, base: str, signup: str = "") -> dict:
    x = TEXT["en"]
    link = f'{base}/digest.html' if base else "digest.html"
    html = (body_html(d, "en", email=True) + forward_html(link, signup)
            + f'<p><a href="{esc(link)}">{x["read_site"]}</a>. {x["fine"]}</p>')
    pub = datetime.combine(d["date"], time(DIGEST_HOUR), NEPAL_TZ)
    return {"guid": f'newsnepal-digest-{d["date"].isoformat()}', "date": d["date"].isoformat(),
            "title": x["feed_item"].format(date=d["date"].isoformat()), "link": link,
            "pubDate": format_datetime(pub.astimezone(timezone.utc)), "html": html}


def read_feed(xml_text: str) -> list[dict]:
    """Items from an earlier digest.xml (ours), so the feed keeps a short history between builds."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    out = []
    for it in root.iter("item"):
        guid = (it.findtext("guid") or "").strip()
        m = re.fullmatch(r"newsnepal-digest-(\d{4}-\d{2}-\d{2})", guid)
        if not m:
            continue
        out.append({"guid": guid, "date": m.group(1), "title": it.findtext("title") or "",
                    "link": it.findtext("link") or "", "pubDate": it.findtext("pubDate") or "",
                    "html": it.findtext("description") or ""})
    return out


def write_feed(cfg: dict, items: list[dict], base: str) -> str:
    x = TEXT["en"]
    def cdata(s: str) -> str:
        return "<![CDATA[" + s.replace("]]>", "]]]]><![CDATA[>") + "]]>"
    entries = "".join(
        f'<item><title>{esc(i["title"])}</title><link>{esc(i["link"])}</link>'
        f'<guid isPermaLink="false">{esc(i["guid"])}</guid><pubDate>{esc(i["pubDate"])}</pubDate>'
        f'<description>{cdata(i["html"])}</description></item>' for i in items)
    site = (base + "/digest.html") if base else "digest.html"
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            f'<title>{esc(x["feed_title"])}</title><link>{esc(site)}</link>'
            f'<description>{esc(x["desc"])}</description><language>en</language>{entries}</channel></rss>\n')


def make(out: Path, cfg: dict, now: datetime | None = None, previous_feed: str = "") -> dict:
    now = now or datetime.now(timezone.utc)
    base = cfg["site"].get("base_url", "").rstrip("/")
    items = _load(out, "items.json").get("items", [])
    rates_data = _load(out, "rates.json")
    rates = pick_rates(rates_data.get("rates", []))
    rates_date = next((str(r.get("date", ""))[:10] for r in rates_data.get("rates", [])
                       if r.get("src") == "nrb" and r.get("date")), "") if rates else ""
    day = digest_date(now)
    # Stories up to the build time on the current day; a day still before DIGEST_HOUR shows yesterday's window.
    end = now if day == now.astimezone(NEPAL_TZ).date() else datetime.combine(
        day + timedelta(days=1), time(DIGEST_HOUR), NEPAL_TZ)
    end = min(end, now)
    d = {"date": day, "rates": rates, "rates_date": rates_date,
         "nepal": pick_stories(items, "nepal", end, N_NEPAL), "crypto": pick_stories(items, "crypto", end, N_CRYPTO)}
    signup = os.environ.get("NEWSLETTER_SIGNUP_URL", "").strip()
    if signup and not signup.startswith("https://"):
        signup = ""
    pages = []
    for lang in build.LANGS:
        name = page_file("digest", lang)
        (out / name).write_text(render(cfg, d, lang, signup), "utf-8")
        pages.append(name)
    # Feed: today's item replaces any older copy of the same day; keep the newest KEEP_DAYS days.
    # An item for a day is only added once it has stories or rates, so an empty early build never mails out.
    old = [i for i in read_feed(previous_feed) if i["date"] != day.isoformat()]
    new = [feed_item(cfg, d, base, signup)] if (d["nepal"] or d["rates"]) else []
    feed = sorted(new + old, key=lambda i: i["date"], reverse=True)[:KEEP_DAYS]
    (out / "digest.xml").write_text(write_feed(cfg, feed, base), "utf-8")
    added = _add_to_sitemap(out, base, pages)
    print(f"  digest: {day} with {len(rates)} NRB rates, {len(d['nepal'])} Nepal + {len(d['crypto'])} crypto stories, "
          f"{len(feed)} feed items, signup {'on' if signup else 'off'}, {added} sitemap entries added")
    return {"digest": d, "feed": feed, "pages": pages, "signup": bool(signup)}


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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--out", default=str(ROOT / "public"))
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text("utf-8"))
    if os.environ.get("SITE_BASE_URL"):
        cfg["site"]["base_url"] = os.environ["SITE_BASE_URL"]
    previous = ""
    base = cfg["site"].get("base_url", "").rstrip("/")
    if base:
        try:
            previous = build.fetch(f"{base}/digest.xml", timeout=15)
        except Exception as e:  # first build, site down or no network: start a fresh feed
            print(f"  digest: no earlier feed ({type(e).__name__})")
    make(Path(args.out), cfg, previous_feed=previous if isinstance(previous, str) else previous.decode("utf-8", "replace"))


if __name__ == "__main__":
    main()
