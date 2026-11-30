"""Offline test for the weekly 'This week in Nepal money' pages. Run: python tests/test_weekly.py"""
import json, sys, tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import weekly  # noqa: E402

cfg = json.loads((HERE.parent / "config.json").read_text("utf-8"))
cfg["site"]["base_url"] = "https://example.org/news"


def day(d, aud, krw=9.8, src="nrb"):
    return {"date": d, "rates": [
        {"code": "AUD", "unit": 1, "buy": aud, "sell": aud + 0.4, "src": src},
        {"code": "KRW", "unit": 100, "buy": krw, "sell": krw + 0.05, "src": src},
        {"code": "EUR", "unit": 1, "buy": 150.0, "sell": 150.6, "src": src}]}


# Newest first, like rates-history.json. 2026-11-28 is a Saturday.
HISTORY = [day("2026-11-30", 89.50), day("2026-11-29", 89.40), day("2026-11-28", 89.12, 9.9),
           day("2026-11-26", 88.70), day("2026-11-22", 88.28, 9.7), day("2026-11-21", 88.00),
           day("2026-11-14", 87.00)]
NOW = datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)
ITEMS = [
    {"title": "NRB keeps policy rate unchanged", "link": "https://b.example/1", "source": "ShareSansar",
     "category": "nepal", "published": "2026-11-29T08:00:00+00:00", "title_ne": "नीतिगत दर यथावत्"},
    {"title": "Remittance inflow rises", "link": "https://c.example/2", "source": "Merolagani",
     "category": "nepal", "published": "2026-11-27T06:00:00+00:00"},
    {"title": "Remittance inflow rises", "link": "https://c.example/2b", "source": "Other",
     "category": "nepal", "published": "2026-11-27T05:00:00+00:00"},
    {"title": "Bitcoin climbs <b>", "link": "https://a.example/3", "source": "CoinDesk", "category": "crypto",
     "published": "2026-11-29T09:00:00+00:00"},
    {"title": "Old NEPSE story", "link": "https://b.example/4", "source": "ShareSansar", "category": "nepal",
     "published": "2026-11-10T08:00:00+00:00"},
    {"title": "Gold <script>alert(1)</script>", "link": "https://d.example/5", "source": "X", "category": "nepal",
     "published": "2026-11-24T08:00:00+00:00"},
]

# Week boundaries: Nepal week runs Sunday to Saturday.
assert weekly.week_end(date(2026, 11, 30)) == date(2026, 12, 5)
assert weekly.week_end(date(2026, 11, 28)) == date(2026, 11, 28)
assert weekly.week_end(date(2026, 11, 22)) == date(2026, 11, 28)

with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    (out / "rates-history.json").write_text(json.dumps({"days": HISTORY}))
    (out / "items.json").write_text(json.dumps({"items": ITEMS}))
    (out / "sitemap.xml").write_text('<?xml version="1.0"?>\n<urlset><url><loc>https://example.org/news/index.html</loc></url></urlset>\n')
    res = weekly.make(out, cfg, NOW)

    live = res["live"]
    # Live week: 7 days ending on the newest NRB day, compared with the last NRB day before it.
    assert live["end"] == date(2026, 11, 30) and live["start"] == date(2026, 11, 24), live
    assert live["base"] == date(2026, 11, 22), live["base"]
    aud = next(r for r in live["rows"] if r["code"] == "AUD")
    assert aud["now"] == 89.50 and aud["then"] == 88.28 and aud["chg"] == 1.22, aud
    assert aud["low"] == 88.70 and aud["high"] == 89.50, aud
    # Only corridor currencies, never EUR; KRW keeps its 100-unit.
    assert [r["code"] for r in live["rows"]] == ["AUD", "KRW"], live["rows"]
    assert next(r for r in live["rows"] if r["code"] == "KRW")["unit"] == 100

    # Completed weeks only (the week ending 2026-12-05 is still running), newest first.
    assert [w["end"] for w in res["weeks"]] == [date(2026, 11, 28), date(2026, 11, 21), date(2026, 11, 14)], res["weeks"]
    w28 = res["weeks"][0]
    assert w28["base"] == date(2026, 11, 21) and w28["rows"][0]["chg"] == 1.12, w28
    # The oldest week has nothing before it: no change shown, never invented.
    assert res["weeks"][-1]["base"] is None and res["weeks"][-1]["rows"][0]["chg"] is None

    # Stories: Nepal only, last 7 days, duplicate titles dropped, newest first.
    titles = [s["title"] for s in res["stories"]]
    assert titles == ["NRB keeps policy rate unchanged", "Remittance inflow rises", "Gold <script>alert(1)</script>"], titles

    for name in ("week.html", "week.ne.html", "week-2026-11-28.html", "week-2026-11-28.ne.html", "week-2026-11-14.html"):
        assert (out / name).exists(), name
    page = (out / "week.html").read_text("utf-8")
    assert "This week in Nepal money" in page and 'rel="canonical" href="https://example.org/news/week.html"' in page
    assert "The Australian dollar rose Rs 1.22 this week, to Rs 89.50" in page, page
    assert "<script>alert" not in page and "&lt;script&gt;" in page  # escaped
    assert 'href="https://b.example/1"' in page and "ShareSansar" in page
    assert 'href="week-2026-11-28.html"' in page and "not financial advice" in page
    assert "Bitcoin" not in page
    ne = (out / "week.ne.html").read_text("utf-8")
    assert "यो हप्ताको नेपाल पैसा" in ne and "नीतिगत दर यथावत्" in ne and 'href="week-2026-11-28.ne.html"' in ne
    old = (out / "week-2026-11-28.html").read_text("utf-8")
    assert "2026-11-22 to 2026-11-28" in old and "Remittance inflow rises" in old and "NRB keeps" not in old
    assert (out / "week-2026-11-21.html").read_text("utf-8").count("No Nepal money stories") == 1
    assert "Old NEPSE story" in (out / "week-2026-11-14.html").read_text("utf-8")

    sm = (out / "sitemap.xml").read_text("utf-8")
    assert "https://example.org/news/week.html" in sm and "https://example.org/news/week-2026-11-28.ne.html" in sm
    assert sm.count("<url>") == 1 + len(res["pages"]), sm
    weekly.make(out, cfg, NOW)  # second run: no duplicate sitemap entries
    assert (out / "sitemap.xml").read_text("utf-8").count("<url>") == 1 + len(res["pages"])

    cap = (out / "share" / "week.txt").read_text("utf-8")
    assert "Australia: 1 AUD = Rs 89.50 (+1.22)" in cap and "https://example.org/news/week.html" in cap, cap
    assert "South Korea: 100 KRW" in cap and "not financial advice" in cap
    capne = (out / "share" / "week.ne.txt").read_text("utf-8")
    assert "अस्ट्रेलिया" in capne and "week.ne.html" in capne
    print("OK: weekly pages")

    # Market-rate days are never shown as NRB rates; nothing at all means no pages and no crash.
    (out / "rates-history.json").write_text(json.dumps({"days": [day("2026-11-30", 90.0, src="market")]}))
    res = weekly.make(out, cfg, NOW)
    assert res["live"] is None and res["pages"] == []
    (out / "rates-history.json").unlink(); (out / "items.json").unlink()
    assert weekly.make(out, cfg, NOW)["pages"] == []
    print("OK: weekly fallbacks")
