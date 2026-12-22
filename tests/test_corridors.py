"""Offline test for the extra currency pages. Run: python tests/test_corridors.py"""
import json, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import build  # noqa: E402
import corridors  # noqa: E402
import topics  # noqa: E402

cfg = json.loads((HERE.parent / "config.json").read_text("utf-8"))
cfg["site"]["base_url"] = "https://example.org/news"
NOW = datetime(2026, 12, 22, 6, 0, tzinfo=timezone.utc)


def rate(code, unit, buy, src="nrb", date="2026-12-22"):
    return {"code": code, "unit": unit, "buy": buy, "sell": round(buy + 0.5, 2), "date": date, "src": src}


# Made-up numbers, for the test only.
RATES = [rate("AUD", 1, 90.0), rate("SAR", 1, 36.0), rate("JPY", 10, 9.0), rate("KWD", 1, 440.0),
         rate("OMR", 1, 350.0), rate("GBP", 1, 180.0, src="market")]  # BHD missing, GBP not from NRB
DAYS = [{"date": "2026-12-22", "rates": RATES}, {"date": "2026-12-21", "rates": [rate("JPY", 10, 8.9)]}]
SITEMAP = '<?xml version="1.0"?>\n<urlset><url><loc>https://example.org/news/index.html</loc></url></urlset>\n'


def site(out: Path, rates: list) -> None:
    (out / "rates.json").write_text(json.dumps({"rates": rates}))
    (out / "rates-history.json").write_text(json.dumps({"days": DAYS}))
    (out / "sitemap.xml").write_text(SITEMAP)
    for lang in build.LANGS:
        (out / build.page_file("rates", lang)).write_text(build.render_rates(cfg, rates, NOW, lang, [], DAYS), "utf-8")
        for c in build.corridors(cfg):
            (out / build.page_file(build.corridor_page(c["code"]), lang)).write_text(
                build.render_corridor(cfg, c, rates, NOW, lang, DAYS), "utf-8")


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    site(out, RATES)
    r = corridors.make(out, cfg, NOW)
    assert sorted(r["pages"]) == sorted(f"{c}-to-npr{x}.html" for c in ("jpy", "kwd", "omr") for x in ("", ".ne"))
    assert not (out / "bhd-to-npr.html").exists() and not (out / "gbp-to-npr.html").exists(), "NRB rates only"

    jpy, jpy_ne = (out / "jpy-to-npr.html").read_text("utf-8"), (out / "jpy-to-npr.ne.html").read_text("utf-8")
    assert "10 JPY =" in jpy and "Rs 9.00" in jpy, "rate shown per NRB's 10 yen unit"
    assert "<td>10,000</td><td>Rs 9,000.00</td>" in jpy, "amounts divide by the unit"
    assert 'href="rates-2026-12-21.html"' in jpy and "+0.10" in jpy, "recent days with change"
    assert "जापानी येन" in jpy_ne and "जापान" in jpy_ne and '<html lang="ne">' in jpy_ne
    assert '<link rel="canonical" href="https://example.org/news/jpy-to-npr.html">' in jpy
    assert "GorkhaPay" not in jpy.split("<main")[1].split("</main>")[0], "GorkhaPay compares AUD only"

    # Links both ways, in the page's own language, never to itself or to a page that was not made.
    for name in ("rates.html", "aud-to-npr.html", "sar-to-npr.html", "jpy-to-npr.html"):
        main = (out / name).read_text("utf-8").split("<main")[1].split("</main>")[0]
        assert 'href="kwd-to-npr.html"' in main and 'href="qar-to-npr.html"' in main, name
        assert f'<a href="{name}">' not in main, name
        assert "bhd-to-npr" not in main and "gbp-to-npr" not in main, name
    assert 'href="omr-to-npr.ne.html"' in (out / "sar-to-npr.ne.html").read_text("utf-8")
    assert r["linked"] == 16, r

    sm = (out / "sitemap.xml").read_text("utf-8")
    assert r["added"] == 6 and sm.count("/kwd-to-npr.html</loc>") == 1

    # The remittance topic links the new pages that exist and skips the others.
    (out / "items.json").write_text('{"items": []}')
    (out / "visa-items.json").write_text('{"items": []}')
    t = next(t for t in topics.TOPICS if t["id"] == "remittance")
    assert topics.live_tools(out, t["tools"], "en")[:2] == ["aud-to-npr", "sar-to-npr"]
    assert "kwd-to-npr" in topics.live_tools(out, t["tools"], "ne")
    assert "bhd-to-npr" not in topics.live_tools(out, t["tools"], "en")
    for lang in build.LANGS:
        assert all(p in topics.TEXT[lang]["tool"] for t in topics.TOPICS for p in t["tools"])

    # Running twice changes nothing.
    before = {p.name: p.read_bytes() for p in out.glob("*.*")}
    corridors.make(out, cfg, NOW)
    assert before == {p.name: p.read_bytes() for p in out.glob("*.*")}

# No NRB rates (market fallback) or no files at all: no pages, nothing touched.
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    site(out, [dict(x, src="market") for x in RATES])
    before = {p.name: p.read_bytes() for p in out.glob("*.*")}
    assert corridors.make(out, cfg, NOW)["pages"] == []
    assert before == {p.name: p.read_bytes() for p in out.glob("*.*")}
with tempfile.TemporaryDirectory() as tmp:
    assert corridors.make(Path(tmp), cfg, NOW)["pages"] == []

print("OK: extra currency pages (NRB only, unit maths, links, sitemap, idempotent)")
