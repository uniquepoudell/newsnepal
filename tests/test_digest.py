"""Offline test for the daily email digest (page + RSS-to-email feed). Run: python tests/test_digest.py"""
import json, os, sys, tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import digest  # noqa: E402

cfg = json.loads((HERE.parent / "config.json").read_text("utf-8"))
cfg["site"]["base_url"] = "https://example.org/news"

RATES = [
    {"code": "USD", "unit": 1, "buy": 135.10, "sell": 135.70, "date": "2026-12-03", "src": "nrb"},
    {"code": "AUD", "unit": 1, "buy": 89.50, "sell": 89.90, "date": "2026-12-03", "src": "nrb"},
    {"code": "KRW", "unit": 100, "buy": 9.80, "sell": 9.85, "date": "2026-12-03", "src": "nrb"},
    {"code": "EUR", "unit": 1, "buy": 150.0, "sell": 150.6, "date": "2026-12-03", "src": "nrb"},
]
ITEMS = [
    {"title": "NRB keeps policy rate unchanged", "link": "https://b.example/1", "source": "ShareSansar",
     "category": "nepal", "published": "2026-12-03T01:00:00+00:00", "title_ne": "नीतिगत दर यथावत्"},
    {"title": "Remittance inflow rises", "link": "https://c.example/2", "source": "ShareSansar",
     "category": "nepal", "published": "2026-12-02T23:00:00+00:00"},
    {"title": "Third ShareSansar story", "link": "https://c.example/3", "source": "ShareSansar",
     "category": "nepal", "published": "2026-12-02T22:00:00+00:00"},
    {"title": "remittance inflow rises", "link": "https://c.example/2b", "source": "Other",
     "category": "nepal", "published": "2026-12-02T21:00:00+00:00"},
    {"title": "Gold <script>alert(1)</script>", "link": "https://d.example/5", "source": "X", "category": "nepal",
     "published": "2026-12-02T20:00:00+00:00"},
    {"title": "Old NEPSE story", "link": "https://b.example/4", "source": "Merolagani", "category": "nepal",
     "published": "2026-11-30T08:00:00+00:00"},
    {"title": "Bitcoin climbs", "link": "https://a.example/6", "source": "CoinDesk", "category": "crypto",
     "published": "2026-12-03T02:00:00+00:00"},
]
# 2026-12-03 06:00 UTC = 11:45 Nepal time, after DIGEST_HOUR.
NOW = datetime(2026, 12, 3, 6, 0, tzinfo=timezone.utc)

# The current digest day switches at DIGEST_HOUR Nepal time, not at UTC midnight.
assert digest.digest_date(NOW) == date(2026, 12, 3)
assert digest.digest_date(datetime(2026, 12, 2, 23, 0, tzinfo=timezone.utc)) == date(2026, 12, 2)  # 04:45 NPT
assert digest.digest_date(datetime(2026, 12, 3, 0, 30, tzinfo=timezone.utc)) == date(2026, 12, 3)  # 06:15 NPT

# Rates: NRB only, corridor currencies only, share-card order; market rates are never shown.
assert [r["code"] for r in digest.pick_rates(RATES)] == ["AUD", "USD", "KRW"]
assert digest.pick_rates([dict(r, src="market") for r in RATES]) == []

os.environ.pop("NEWSLETTER_SIGNUP_URL", None)
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    (out / "items.json").write_text(json.dumps({"items": ITEMS}))
    (out / "rates.json").write_text(json.dumps({"rates": RATES}))
    (out / "sitemap.xml").write_text('<?xml version="1.0"?>\n<urlset><url><loc>https://example.org/news/index.html</loc></url></urlset>\n')
    older_feed = digest.write_feed(cfg, [
        {"guid": "newsnepal-digest-2026-12-02", "date": "2026-12-02", "title": "Yesterday", "link": "x",
         "pubDate": "Wed, 02 Dec 2026 00:15:00 +0000", "html": "<p>old</p>"},
        {"guid": "newsnepal-digest-2026-12-03", "date": "2026-12-03", "title": "Early copy", "link": "x",
         "pubDate": "Thu, 03 Dec 2026 00:15:00 +0000", "html": "<p>early</p>"},
    ] + [{"guid": f"newsnepal-digest-2026-11-{d:02d}", "date": f"2026-11-{d:02d}", "title": "t", "link": "x",
          "pubDate": "", "html": ""} for d in range(10, 30)], "")
    res = digest.make(out, cfg, NOW, previous_feed=older_feed)

    d = res["digest"]
    # Stories: last 24 hours, newest first, title once (case-insensitive), at most 2 per publisher.
    assert [s["title"] for s in d["nepal"]] == ["NRB keeps policy rate unchanged", "Remittance inflow rises",
                                               "Gold <script>alert(1)</script>"], d["nepal"]
    assert [s["title"] for s in d["crypto"]] == ["Bitcoin climbs"]
    assert d["rates_date"] == "2026-12-03"

    page = (out / "digest.html").read_text("utf-8")
    assert "Today in Nepal money" in page and 'rel="canonical" href="https://example.org/news/digest.html"' in page
    assert "Rs 89.50" in page and "100 KRW" in page and "EUR" not in page.split("<main")[1]
    assert "<script>alert" not in page and "&lt;script&gt;" in page  # escaped
    assert 'type="application/rss+xml"' in page and "digest-signup" not in page  # signup hidden until set
    ne = (out / "digest.ne.html").read_text("utf-8")
    assert "आजको नेपाल पैसा" in ne and "नीतिगत दर यथावत्" in ne

    # Feed: valid RSS, today's item replaces the early copy, yesterday kept, capped at KEEP_DAYS.
    root = ET.fromstring((out / "digest.xml").read_text("utf-8"))
    guids = [i.findtext("guid") for i in root.iter("item")]
    assert guids[0] == "newsnepal-digest-2026-12-03" and guids[1] == "newsnepal-digest-2026-12-02", guids
    assert len(guids) == digest.KEEP_DAYS and len(set(guids)) == len(guids), guids
    first = next(root.iter("item"))
    html = first.findtext("description")
    assert "NRB keeps policy rate unchanged" in html and "&lt;script&gt;" in html and "early" not in html
    assert first.findtext("link") == "https://example.org/news/digest.html"
    # Forward-to-a-friend line; with no signup link yet, the forwarded reader is sent to the digest page.
    assert "Forward this email" in html and 'Got this from a friend' in html, html
    assert 'href="https://example.org/news/digest.html"' in html and "Get it free" not in html
    assert first.findtext("pubDate") == "Thu, 03 Dec 2026 00:15:00 +0000", first.findtext("pubDate")  # 06:00 NPT

    sm = (out / "sitemap.xml").read_text("utf-8")
    assert "/digest.html</loc>" in sm and "/digest.ne.html</loc>" in sm and "digest.xml" not in sm
    digest.make(out, cfg, NOW, previous_feed=(out / "digest.xml").read_text("utf-8"))
    assert (out / "sitemap.xml").read_text("utf-8").count("/digest.html</loc>") == 1  # idempotent

    # Signup button shows only for an https link the owner set.
    os.environ["NEWSLETTER_SIGNUP_URL"] = "javascript:alert(1)"
    assert not digest.make(out, cfg, NOW)["signup"]
    os.environ["NEWSLETTER_SIGNUP_URL"] = "https://buttondown.example/newsnepal"
    assert digest.make(out, cfg, NOW)["signup"]
    assert 'href="https://buttondown.example/newsnepal"' in (out / "digest.html").read_text("utf-8")
    mail = next(ET.fromstring((out / "digest.xml").read_text("utf-8")).iter("item")).findtext("description")
    assert 'Get it free every morning' in mail and 'href="https://buttondown.example/newsnepal"' in mail, mail
    assert digest.forward_html("https://x.example/d", "https://s.example/\"><b>").count("<b>") == 0  # escaped
    os.environ.pop("NEWSLETTER_SIGNUP_URL")

    # Empty build (no stories, no NRB rates): pages still written, but no empty email goes out.
    (out / "items.json").write_text(json.dumps({"items": []}))
    (out / "rates.json").write_text("not json")
    res = digest.make(out, cfg, NOW, previous_feed="<broken")
    assert res["feed"] == [] and (out / "digest.html").exists()
    assert "has not published rates" in (out / "digest.html").read_text("utf-8")

print("OK: daily digest (page, RSS-to-email feed, signup hidden until set, forward line, empty-day guard)")
