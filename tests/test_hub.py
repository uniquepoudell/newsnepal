"""Offline test for the "Nepal money today" hub page. Run: python tests/test_hub.py"""
import json, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import hub  # noqa: E402
import sitelinks  # noqa: E402

cfg = json.loads((HERE.parent / "config.json").read_text("utf-8"))
cfg["site"]["base_url"] = "https://example.org/news"

RATES = [
    {"code": "USD", "unit": 1, "buy": 135.10, "sell": 135.70, "date": "2026-12-15", "src": "nrb"},
    {"code": "AUD", "unit": 1, "buy": 89.50, "sell": 89.90, "date": "2026-12-15", "src": "nrb"},
    {"code": "KRW", "unit": 100, "buy": 9.80, "sell": 9.85, "date": "2026-12-15", "src": "nrb"},
    {"code": "EUR", "unit": 1, "buy": 150.0, "sell": 150.6, "date": "2026-12-15", "src": "nrb"},
]
SITEMAP = '<?xml version="1.0"?>\n<urlset><url><loc>https://example.org/news/index.html</loc></url></urlset>\n'


def site(tmp: str, rates: list, pages: list[str]) -> Path:
    out = Path(tmp)
    (out / "rates.json").write_text(json.dumps({"rates": rates}))
    (out / "sitemap.xml").write_text(SITEMAP)
    for p in pages:
        (out / p).write_text("<html><head></head><body><footer><p>f</p></footer></body></html>", "utf-8")
    return out


EXISTING = ["rates.html", "rates.ne.html", "aud-to-npr.html", "aud-to-npr.ne.html", "usd-to-npr.html",
            "digest.html", "digest.ne.html", "week.html", "topic-nepse.html", "topic-gold.html",
            "topic-gold.ne.html", "topics.html", "index.html"]

with tempfile.TemporaryDirectory() as tmp:
    out = site(tmp, RATES, EXISTING)
    r = hub.make(out, cfg)
    assert r["pages"] == ["money.html", "money.ne.html"], r
    assert [x["code"] for x in r["rates"]] == ["AUD", "USD", "KRW"], "NRB corridor currencies, share-card order"
    assert r["rates_date"] == "2026-12-15"

    en = (out / "money.html").read_text("utf-8")
    ne = (out / "money.ne.html").read_text("utf-8")
    assert "<h1>Nepal money today</h1>" in en and "<h1>आजको नेपाल पैसा</h1>" in ne
    assert "<title>Nepal money today" in en
    assert '<link rel="canonical" href="https://example.org/news/money.html">' in en
    assert 'hreflang="ne" href="https://example.org/news/money.ne.html"' in en
    # Rates: NRB buying, each currency links to its corridor page only when that page exists.
    assert "Rs 89.50" in en and "100 KRW" in en and "EUR" not in en.split("<main")[1].split("</main>")[0]
    assert '<a href="aud-to-npr.html">Australia</a>' in en
    assert '<a href="usd-to-npr.html">USA</a>' in en
    assert 'href="krw-to-npr.html"' not in en, "no link to a missing corridor page"
    assert "NRB rates for 2026-12-15." in en
    # Links: only to pages that exist, in the page's own language.
    for href in ("rates.html", "digest.html", "week.html", "topic-nepse.html", "topic-gold.html", "topics.html"):
        assert f'href="{href}"' in en, href
    for href in ("rates-archive.html", "topic-nrb.html", "topic-bitcoin.html"):
        assert f'href="{href}"' not in en, href
    assert 'href="topic-gold.ne.html"' in ne and 'href="week.ne.html"' not in ne and 'href="week.html"' not in ne
    assert 'href="aud-to-npr.ne.html"' in ne and 'href="usd-to-npr.ne.html"' not in ne
    # Sister-site comparison link and our checklists (from config, never a payment link).
    gp = cfg["rates_page"]["remittance_compare_url"]
    assert f'href="{gp}"' in en
    for p in cfg["products"]["items"]:
        assert p["url"] in en and "buy.stripe.com" not in p["url"]
    assert "not financial or investment advice" in en and "वित्तीय वा लगानी सल्लाह होइन" in ne
    # Sitemap gets both pages once, even if run twice.
    sm = (out / "sitemap.xml").read_text("utf-8")
    assert "<loc>https://example.org/news/money.html</loc>" in sm and "money.ne.html</loc>" in sm
    hub.make(out, cfg)
    assert (out / "sitemap.xml").read_text("utf-8").count("money.html</loc>") == 1

    # Footer "Explore" line (sitelinks.py, the next step) now links the hub, first.
    sitelinks.run(out, cfg["site"]["base_url"])
    idx = (out / "index.html").read_text("utf-8")
    assert 'href="money.html"' in idx and idx.index('href="money.html"') < idx.index('href="week.html"')
    mo = (out / "money.html").read_text("utf-8")
    assert 'class="foot-explore"' in mo and '<a href="money.html">' not in mo.split('class="foot-explore"')[1]

# Market rates only (NRB down): no numbers of ours, a pointer to the rates page instead.
with tempfile.TemporaryDirectory() as tmp:
    out = site(tmp, [dict(x, src="market") for x in RATES], [])
    r = hub.make(out, cfg)
    en = (out / "money.html").read_text("utf-8")
    assert r["rates"] == [] and "Rs " not in en and "not available in this update" in en
    main = en.split("<main")[1].split("</main>")[0]
    assert 'href="rates.html"' not in main, "no link to a missing page (the site nav is the shell's own)"

# No sitemap or no base URL: pages still written, nothing crashes.
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    c2 = json.loads(json.dumps(cfg))
    c2["site"]["base_url"] = ""
    hub.make(out, c2)
    assert (out / "money.html").exists() and (out / "money.ne.html").exists()

print("hub tests passed")
