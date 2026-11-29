"""Offline test for the daily share card. Run: python tests/test_share_card.py"""
import json, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import share_card  # noqa: E402

RATES = [
    {"code": "USD", "unit": 1, "buy": 136.5, "sell": 137.1, "date": "2026-11-29", "src": "nrb"},
    {"code": "AUD", "unit": 1, "buy": 89.12, "sell": 89.55, "date": "2026-11-29", "src": "nrb"},
    {"code": "KRW", "unit": 100, "buy": 9.8, "sell": 9.85, "date": "2026-11-29", "src": "nrb"},
    {"code": "EUR", "unit": 1, "buy": 150.0, "sell": 150.6, "date": "2026-11-29", "src": "nrb"},
]
ITEMS = [
    {"title": "Bitcoin climbs", "link": "https://a.example/1", "source": "CoinDesk", "category": "crypto",
     "published": "2026-11-29T09:00:00+00:00"},
    {"title": "NRB keeps policy rate unchanged in its review of the monetary policy for the second quarter",
     "link": "https://b.example/2", "source": "ShareSansar", "category": "nepal", "published": "2026-11-29T08:00:00+00:00"},
    {"title": "NEPSE gains 20 points", "link": "https://b.example/3", "source": "ShareSansar", "category": "nepal",
     "published": "2026-11-29T07:00:00+00:00"},
    {"title": "Remittance inflow rises", "link": "https://c.example/4", "source": "Merolagani", "category": "nepal",
     "published": "2026-11-29T06:00:00+00:00", "title_ne": "रेमिट्यान्स बढ्यो"},
    {"title": "", "link": "https://d.example/5", "source": "X", "category": "nepal"},
]

with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    (out / "rates.json").write_text(json.dumps({"rates": RATES}))
    (out / "items.json").write_text(json.dumps({"items": ITEMS}))
    res = share_card.make(out, "https://example.org/news", datetime(2026, 11, 29, tzinfo=timezone.utc))

    # Rates: only the corridor currencies, in card order, never invented.
    assert [r["code"] for r in res["rates"]] == ["AUD", "USD", "KRW"], res["rates"]
    assert res["day"] == "2026-11-29"
    # Headlines: Nepal first, one per publisher first, empty titles dropped.
    titles = [h["title"] for h in res["headlines"]]
    assert titles[0].startswith("NRB keeps"), titles
    assert titles[1] == "Remittance inflow rises", titles
    assert "Bitcoin climbs" in titles and len(titles) == 3, titles

    en = (out / "share" / "today.txt").read_text("utf-8")
    ne = (out / "share" / "today.ne.txt").read_text("utf-8")
    assert "1 AUD = Rs 89.12" in en and "100 KRW = Rs 9.80" in en, en
    assert "Nepal Rastra Bank" in en and "not financial advice" in en
    assert "https://example.org/news/" in en
    assert "रेमिट्यान्स बढ्यो" in ne and "नेपाल राष्ट्र बैंक" in ne and "अस्ट्रेलिया: 1 AUD = रु 89.12" in ne, ne
    page = (out / "share" / "index.html").read_text("utf-8")
    assert 'name="robots" content="noindex"' in page and "posted automatically" in page
    assert "&lt;" not in en  # captions are plain text
    if res["png"]:
        png = (out / "share" / "today.png").read_bytes()
        assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) < 400_000, len(png)
        from PIL import Image
        import io
        assert Image.open(io.BytesIO(png)).size == (1080, 1080)
    print("OK: share card")

    # Market-rate fallback must be labelled as such, never as NRB.
    (out / "rates.json").write_text(json.dumps({"rates": [dict(RATES[1], src="market")]}))
    share_card.make(out, "", datetime(2026, 11, 29, tzinfo=timezone.utc))
    en = (out / "share" / "today.txt").read_text("utf-8")
    assert "market rates" in en and "from Nepal Rastra Bank" not in en, en
    # Missing inputs: still writes captions, no crash.
    (out / "rates.json").unlink(); (out / "items.json").unlink()
    res = share_card.make(out)
    assert res["rates"] == [] and res["headlines"] == []
    assert (out / "share" / "today.txt").exists()
    print("OK: share card fallbacks")
