"""'This week in Nepal money': a weekly summary page built from the finished site folder.

Reads rates-history.json and items.json from a built site folder (after scripts/build.py) and writes:
  week.html, week.ne.html                 the last 7 days: NRB rate change for the currencies Nepalis
                                          abroad send home from, plus the week's top Nepal money stories
  week-YYYY-MM-DD.html (+ .ne.html)       one fixed page per Nepal week (Sunday to Saturday, named by the
                                          Saturday), rates from the saved NRB history
  share/week.txt, share/week.ne.txt       ready-to-paste weekend captions (never posted automatically)
and adds the pages to sitemap.xml.

Only rates Nepal Rastra Bank published are used; a week without NRB days gets no page. Stories link out to
the publisher with credit. Runs as its own workflow step so it never needs changes to build.py.

Run: python scripts/weekly.py --out public
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402  (page shell, styles and helpers shared with the main site)
from build import esc, page_file, page_shell, _rs, NEPAL_TZ, NRB_FOREX_PAGE  # noqa: E402
from share_card import CODES  # noqa: E402

TEXT = {
    "en": {
        "title": "This week in Nepal money: rupee rates and top stories, {start} to {end}",
        "title_live": "This week in Nepal money: rupee exchange rates and top stories",
        "desc": "How the Nepali rupee moved against the Australian dollar, US dollar, Gulf currencies, Malaysian ringgit and Korean won from {start} to {end} (Nepal Rastra Bank buying rates), plus the week's top Nepal money stories.",
        "h1": "This week in Nepal money",
        "sub": "{start} to {end}",
        "rates_h": "Exchange rates this week",
        "lead_up": "The Australian dollar rose Rs {d} this week, to Rs {now} per AUD (from Rs {then} on {then_date}).",
        "lead_down": "The Australian dollar fell Rs {d} this week, to Rs {now} per AUD (from Rs {then} on {then_date}).",
        "lead_same": "The Australian dollar did not move this week: Rs {now} per AUD.",
        "cur": "Currency", "unit": "Unit", "now": "Buying {date}", "then": "Buying {date}",
        "chg": "Change", "range": "Week low to high",
        "note": "Nepal Rastra Bank buying rates in rupees, per the unit shown. NRB publishes rates on most days; "
                "the change is from the last NRB day before this week.",
        "stories_h": "Top Nepal money stories this week",
        "stories_none": "No Nepal money stories saved for this week.",
        "by": "from",
        "older_h": "Earlier weeks",
        "live_link": "This week",
        "rates_link": "Today's NRB rates",
        "topics_link": "News by topic",
        "send_h": "Sending money to Nepal from Australia?",
        "send_p": "Compare what Remitly, Wise, Western Union and others deliver in rupees before you send.",
        "send_btn": "Compare transfer services",
        "official": "Official rates: Nepal Rastra Bank",
        "fine": "News and information only, not financial advice. Banks and transfer services use their own rates.",
        "cap_head": "This week in Nepal money ({start} to {end})",
        "cap_rates": "Nepal Rastra Bank buying rates, change over the week:",
        "cap_stories": "Top stories:",
        "cap_more": "Full summary: {url}",
    },
    "ne": {
        "title": "यो हप्ताको नेपाल पैसा: विनिमय दर र मुख्य समाचार, {start} देखि {end}",
        "title_live": "यो हप्ताको नेपाल पैसा: रुपैयाँको विनिमय दर र मुख्य समाचार",
        "desc": "{start} देखि {end} सम्म अस्ट्रेलियाली डलर, अमेरिकी डलर, खाडीका मुद्रा, मलेसियन रिङ्गेट र कोरियन वनसँग नेपाली रुपैयाँ कति घटबढ भयो (नेपाल राष्ट्र बैंकको खरिद दर) र हप्ताका मुख्य आर्थिक समाचार।",
        "h1": "यो हप्ताको नेपाल पैसा",
        "sub": "{start} देखि {end} सम्म",
        "rates_h": "यो हप्ताको विनिमय दर",
        "lead_up": "यो हप्ता अस्ट्रेलियाली डलर रु {d} ले बढ्यो: अहिले १ AUD = रु {now} ({then_date} मा रु {then})।",
        "lead_down": "यो हप्ता अस्ट्रेलियाली डलर रु {d} ले घट्यो: अहिले १ AUD = रु {now} ({then_date} मा रु {then})।",
        "lead_same": "यो हप्ता अस्ट्रेलियाली डलर स्थिर रह्यो: १ AUD = रु {now}।",
        "cur": "मुद्रा", "unit": "एकाइ", "now": "खरिद {date}", "then": "खरिद {date}",
        "chg": "फरक", "range": "हप्ताको न्यून देखि उच्च",
        "note": "नेपाल राष्ट्र बैंकको खरिद दर, देखाइएको एकाइ अनुसार रुपैयाँमा। फरक यो हप्ता अघिको अन्तिम दरसँग तुलना गरिएको हो।",
        "stories_h": "यो हप्ताका मुख्य आर्थिक समाचार",
        "stories_none": "यो हप्ताका लागि कुनै समाचार सुरक्षित छैन।",
        "by": "स्रोत",
        "older_h": "अघिल्ला हप्ताहरू",
        "live_link": "यो हप्ता",
        "rates_link": "आजको राष्ट्र बैंक दर",
        "topics_link": "विषयअनुसार समाचार",
        "send_h": "अस्ट्रेलियाबाट नेपाल पैसा पठाउँदै हुनुहुन्छ?",
        "send_p": "पठाउनुअघि Remitly, Wise, Western Union र अरूले रुपैयाँमा कति दिन्छन् तुलना गर्नुहोस्।",
        "send_btn": "सेवाहरू तुलना गर्नुहोस्",
        "official": "आधिकारिक दर: नेपाल राष्ट्र बैंक",
        "fine": "समाचार र जानकारी मात्र, वित्तीय सल्लाह होइन। बैंक र रेमिट सेवाले आफ्नै दर प्रयोग गर्छन्।",
        "cap_head": "यो हप्ताको नेपाल पैसा ({start} देखि {end})",
        "cap_rates": "नेपाल राष्ट्र बैंकको खरिद दर, हप्ताभरिको फरक:",
        "cap_stories": "मुख्य समाचार:",
        "cap_more": "पूरा विवरण: {url}",
    },
}


def _load(out: Path, name: str) -> dict:
    try:
        return json.loads((out / name).read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def _d(s: str) -> date | None:
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def week_page(end: date) -> str:
    return f"week-{end.isoformat()}"


def week_end(d: date) -> date:
    """The Saturday that ends d's Nepal week (Sunday to Saturday)."""
    return d + timedelta(days=(5 - d.weekday()) % 7)


def nrb_days(history: list[dict]) -> list[dict]:
    """History days that hold NRB rates, oldest first, with parsed dates."""
    out = []
    for h in history:
        d = _d(h.get("date", ""))
        rates = [r for r in h.get("rates", []) if r.get("buy") and str(r.get("src", "nrb")) == "nrb"]
        if d and rates:
            out.append({"date": d, "rates": {str(r["code"]).upper(): r for r in rates}})
    return sorted(out, key=lambda x: x["date"])


def week_rates(days: list[dict], end: date) -> dict | None:
    """Rate change for the 7 days ending on `end`, or None when NRB published nothing in that window."""
    start = end - timedelta(days=6)
    inside = [d for d in days if start <= d["date"] <= end]
    if not inside:
        return None
    before = [d for d in days if d["date"] < start]
    base = before[-1] if before else inside[0]
    last = inside[-1]
    rows = []
    for code, country, country_ne in CODES:
        r = last["rates"].get(code)
        b = base["rates"].get(code)
        if not r:
            continue
        unit = int(r.get("unit") or 1)
        seen = [float(d["rates"][code]["buy"]) for d in inside
                if code in d["rates"] and int(d["rates"][code].get("unit") or 1) == unit]
        then = float(b["buy"]) if b and int(b.get("unit") or 1) == unit and b is not r else None
        rows.append({"code": code, "country": country, "country_ne": country_ne, "unit": unit,
                     "now": float(r["buy"]), "then": then,
                     "chg": round(float(r["buy"]) - then, 2) if then is not None else None,
                     "low": min(seen), "high": max(seen)})
    if not rows:
        return None
    return {"start": start, "end": end, "last": last["date"], "base": base["date"] if base is not last else None,
            "rows": rows}


def week_stories(items: list[dict], start: datetime, end: datetime, n: int = 10) -> list[dict]:
    """Nepal stories published in [start, end), newest first, one title once, at most 3 per publisher."""
    picked, seen, per_src = [], set(), {}
    pool = [i for i in items if i.get("category") == "nepal" and i.get("link") and (i.get("title") or "").strip()]
    for it in sorted(pool, key=lambda i: i.get("published") or "", reverse=True):
        p = build.parse_date(it.get("published"))
        if not p or not (start <= p < end):
            continue
        key = it["title"].strip().lower()
        src = it.get("source", "")
        if key in seen or per_src.get(src, 0) >= 3:
            continue
        seen.add(key)
        per_src[src] = per_src.get(src, 0) + 1
        picked.append(it)
        if len(picked) == n:
            break
    return picked


def _chg_cell(c: float | None) -> str:
    if c is None:
        return '<td class="chg">–</td>'
    if c > 0:
        return f'<td class="chg up"><span aria-hidden="true">▲</span> +{_rs(c)}</td>'
    if c < 0:
        return f'<td class="chg down"><span aria-hidden="true">▼</span> −{_rs(-c)}</td>'
    return '<td class="chg same">0.00</td>'


def lead(w: dict, lang: str) -> str:
    x = TEXT[lang]
    aud = next((r for r in w["rows"] if r["code"] == "AUD" and r["unit"] == 1), None)
    if not aud or aud["chg"] is None:
        return ""
    key = "lead_up" if aud["chg"] > 0 else "lead_down" if aud["chg"] < 0 else "lead_same"
    return x[key].format(d=_rs(abs(aud["chg"])), now=_rs(aud["now"]), then=_rs(aud["then"]),
                         then_date=w["base"].isoformat())


def rates_html(w: dict, lang: str) -> str:
    x = TEXT[lang]
    li = 1 if lang == "ne" else 0
    body = "".join(
        f'<tr><td><b>{esc(r["code"])}</b> <span class="muted">{esc(r["country_ne"] if li else r["country"])}</span></td>'
        f'<td>{r["unit"]}</td><td>{_rs(r["then"]) if r["then"] is not None else "–"}</td><td>{_rs(r["now"])}</td>'
        f'{_chg_cell(r["chg"])}<td class="chg" style="white-space:nowrap">{_rs(r["low"])}–{_rs(r["high"])}</td></tr>' for r in w["rows"])
    then_date = w["base"].isoformat() if w["base"] else "–"
    head = (f'<th>{x["cur"]}</th><th>{x["unit"]}</th><th>{x["then"].format(date=esc(then_date))}</th>'
            f'<th>{x["now"].format(date=esc(w["last"].isoformat()))}</th><th>{x["chg"]}</th><th>{x["range"]}</th>')
    return (f'<div class="table-scroll"><table class="rates"><thead><tr>{head}</tr></thead><tbody>{body}</tbody>'
            f'</table></div><p class="muted small">{x["note"]}</p>')


def stories_html(stories: list[dict], lang: str) -> str:
    x = TEXT[lang]
    if not stories:
        return f'<p class="muted">{x["stories_none"]}</p>'
    lis = "".join(
        f'<li><a href="{esc(s["link"])}" rel="noopener">{esc((s.get("title_ne") if lang == "ne" else "") or s["title"])}</a>'
        f' <span class="muted small">{x["by"]} {esc(s.get("source", ""))}</span></li>' for s in stories)
    return f'<ol class="week-stories">{lis}</ol>'


def render(cfg: dict, w: dict, stories: list[dict], lang: str, *, base_name: str, older: list[date]) -> str:
    x = TEXT[lang]
    s = cfg["site"]
    start, end = w["start"].isoformat(), w["end"].isoformat()
    parts = [f'<p class="crumbs"><a href="{page_file("rates", lang)}">{x["rates_link"]}</a>'
             + (f' · <a href="{page_file("week", lang)}">{x["live_link"]}</a>' if base_name != "week" else "")
             + f' · <a href="{page_file("topics", lang)}">{x["topics_link"]}</a></p>',
             f'<h1>{x["h1"]}</h1><p class="updated">{x["sub"].format(start=esc(start), end=esc(end))}</p>']
    ld = lead(w, lang)
    if ld:
        parts.append(f'<p class="lead"><b>{esc(ld)}</b></p>')
    parts.append(f'<h2>{x["rates_h"]}</h2>{rates_html(w, lang)}')
    parts.append(f'<h2>{x["stories_h"]}</h2>{stories_html(stories, lang)}')
    gp = ((cfg.get("rates_page") or {}).get("remittance_compare_url") or "").strip()
    if gp:
        parts.append(f'<aside class="box send-box"><h2>{x["send_h"]}</h2><p>{x["send_p"]}</p>'
                     f'<a class="btn btn-support" href="{esc(gp)}">{x["send_btn"]}</a></aside>')
    if older:
        lis = "".join(f'<li><a href="{page_file(week_page(d), lang)}">{esc((d - timedelta(days=6)).isoformat())} – '
                      f'{esc(d.isoformat())}</a></li>' for d in older)
        parts.append(f'<h2>{x["older_h"]}</h2><ul class="day-list">{lis}</ul>')
    parts.append(f'<p class="muted small"><a href="{NRB_FOREX_PAGE}" rel="noopener">{x["official"]}</a>. {x["fine"]}</p>')
    title = x["title_live"] if base_name == "week" else x["title"].format(start=start, end=end)
    return page_shell(cfg, lang, base_name, f'{title} | {s["title"]}',
                      f'<main id="main" class="wrap prose rates-page">{"".join(parts)}</main>',
                      description=x["desc"].format(start=start, end=end), nav_as="rates")


def caption(w: dict, stories: list[dict], url: str, lang: str) -> str:
    x = TEXT[lang]
    lines = [x["cap_head"].format(start=w["start"].isoformat(), end=w["end"].isoformat())]
    ld = lead(w, lang)
    if ld:
        lines += ["", ld]
    lines += ["", x["cap_rates"]]
    for r in w["rows"]:
        name = r["country_ne"] if lang == "ne" else r["country"]
        chg = "" if r["chg"] is None else (f" ({'+' if r['chg'] > 0 else '−' if r['chg'] < 0 else ''}{_rs(abs(r['chg']))})")
        lines.append(f"{name}: {r['unit']} {r['code']} = Rs {_rs(r['now'])}{chg}")
    if stories:
        lines += ["", x["cap_stories"]]
        for st in stories[:3]:
            t = (st.get("title_ne") if lang == "ne" else "") or st["title"]
            lines.append(f"- {t} ({st.get('source', '')})")
    lines += ["", x["cap_more"].format(url=url), x["fine"]]
    return "\n".join(lines) + "\n"


def add_to_sitemap(out: Path, base: str, pages: list[str]) -> int:
    sm = out / "sitemap.xml"
    if not base or not sm.exists():
        return 0
    text = sm.read_text("utf-8")
    new = [p for p in pages if f"/{p}</loc>" not in text]
    urls = "".join(f"<url><loc>{esc(base.rstrip('/') + '/' + p)}</loc></url>" for p in new)
    if "</urlset>" not in text:
        return 0
    sm.write_text(text.replace("</urlset>", urls + "</urlset>"), "utf-8")
    return len(new)


def make(out: Path, cfg: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    days = nrb_days(_load(out, "rates-history.json").get("days", []))
    items = _load(out, "items.json").get("items", [])
    base = cfg["site"].get("base_url", "").rstrip("/")
    result = {"live": None, "weeks": [], "pages": []}
    if not days:
        print("  weekly: no NRB rate history, no weekly pages")
        return result
    today = now.astimezone(NEPAL_TZ).date()
    # Completed Nepal weeks (ending on a Saturday before today) that have NRB days, newest first.
    ends = sorted({week_end(d["date"]) for d in days if week_end(d["date"]) < today}, reverse=True)
    weeks = [w for w in (week_rates(days, e) for e in ends) if w]
    live = week_rates(days, days[-1]["date"])
    live_stories = week_stories(items, now - timedelta(days=7), now + timedelta(minutes=1))
    pages = []
    for lang in build.LANGS:
        for w in weeks:
            t0 = datetime.combine(w["start"], time(0), NEPAL_TZ)
            st = week_stories(items, t0, t0 + timedelta(days=7))
            name = page_file(week_page(w["end"]), lang)
            older = [o["end"] for o in weeks if o["end"] != w["end"]][:8]
            (out / name).write_text(render(cfg, w, st, lang, base_name=week_page(w["end"]), older=older), "utf-8")
            pages.append(name)
        name = page_file("week", lang)
        (out / name).write_text(render(cfg, live, live_stories, lang, base_name="week",
                                       older=[o["end"] for o in weeks][:12]), "utf-8")
        pages.append(name)
    share = out / "share"
    share.mkdir(parents=True, exist_ok=True)
    url = (base or "https://uniquepoudell.github.io/newsnepal") + "/week.html"
    (share / "week.txt").write_text(caption(live, live_stories, url, "en"), "utf-8")
    (share / "week.ne.txt").write_text(caption(live, live_stories, url.replace("week.html", "week.ne.html"), "ne"), "utf-8")
    added = add_to_sitemap(out, base, pages)
    print(f"  weekly: live page {live['start']} to {live['end']}, {len(weeks)} past weeks, "
          f"{len(live_stories)} stories, {added} sitemap entries added")
    return {"live": live, "weeks": weeks, "pages": pages, "stories": live_stories}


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
