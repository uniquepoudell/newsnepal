"""Offline test for the "Advertise with News Nepal" page. Run: python tests/test_advertise.py"""
import copy, json, os, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import advertise  # noqa: E402
import sitelinks  # noqa: E402

cfg = json.loads((HERE.parent / "config.json").read_text("utf-8"))
cfg["site"]["base_url"] = "https://example.org/news"
cfg["monetization"]["sponsor"] = {"text": "", "url": ""}
cfg["monetization"]["contact_email"] = ""
os.environ.pop("ADVERTISE_CONTACT_URL", None)
os.environ.pop("GITHUB_REPOSITORY", None)

SITEMAP = '<?xml version="1.0"?>\n<urlset><url><loc>https://example.org/news/index.html</loc></url></urlset>\n'
HOME = ('<html><head></head><body><main><aside class="side"><section class="box">tip</section></aside></main>'
        '<footer><p>f</p></footer></body></html>')


def site(tmp: str, pages: list[str]) -> Path:
    out = Path(tmp)
    (out / "sitemap.xml").write_text(SITEMAP)
    for p in pages:
        text = HOME if p.startswith("index") else "<html><head></head><body><footer><p>f</p></footer></body></html>"
        (out / p).write_text(text, "utf-8")
    return out


with tempfile.TemporaryDirectory() as tmp:
    out = site(tmp, ["index.html", "index.ne.html", "money.html", "aud-to-npr.html", "visa.html", "visa.ne.html"])
    r = advertise.make(out, cfg)
    assert r["pages"] == ["advertise.html", "advertise.ne.html"], r
    en = (out / "advertise.html").read_text("utf-8")
    ne = (out / "advertise.ne.html").read_text("utf-8")
    main_en = en.split("<main")[1].split("</main>")[0]
    assert "<h1>Advertise with News Nepal</h1>" in en and "<h1>News Nepal मा विज्ञापन</h1>" in ne
    assert "<title>Advertise with News Nepal" in en
    assert '<link rel="canonical" href="https://example.org/news/advertise.html">' in en
    assert 'hreflang="ne" href="https://example.org/news/advertise.ne.html"' in en
    # Audience pages: only ones that exist, in the page's own language.
    for href in ("money.html", "aud-to-npr.html", "visa.html"):
        assert f'href="{href}"' in main_en, href
    for href in ("sar-to-npr.html", "digest.html", "topics.html"):
        assert f'href="{href}"' not in main_en, href
    assert 'href="visa.ne.html"' in ne and 'href="money.ne.html"' not in ne
    # Honest page: no invented numbers or prices, clear labelling, the turn-down list.
    assert "don\u2019t publish visitor numbers" in en and "Prices are agreed with each sponsor" in en
    for bad in ("$", "A$", "visitors a month", "readers a month", "Rs "):
        assert bad not in main_en, bad
    assert "Crypto exchanges" in en and "Hundi" in en and "MARN" in en and "AUSTRAC" in en
    assert "buy.stripe.com" not in en, "no payment link on the advertise page"
    assert "क्रिप्टो एक्सचेन्ज" in ne and "हुन्डी" in ne
    # Contact falls back to a pre-filled public GitHub issue, with a privacy note.
    assert r["public"] and r["contact"].startswith("https://github.com/uniquepoudell/newsnepal/issues/new?title=")
    assert "public enquiry on GitHub" in en and "सार्वजनिक सोधपुछ" in ne
    # Home sidebar box: last in the sidebar, links the page, not duplicated on a second run.
    idx = (out / "index.html").read_text("utf-8")
    assert r["home"] == 2
    side = idx.split('<aside class="side">')[1].split("</aside>")[0]
    assert side.index("tip") < side.index("Sponsor this spot") and 'href="advertise.html"' in side
    assert 'href="advertise.ne.html"' in (out / "index.ne.html").read_text("utf-8")
    # Sitemap gets both pages once, even if run twice; box stays single.
    advertise.make(out, cfg)
    assert (out / "sitemap.xml").read_text("utf-8").count("advertise.html</loc>") == 1
    assert "advertise.ne.html</loc>" in (out / "sitemap.xml").read_text("utf-8")
    assert (out / "index.html").read_text("utf-8").count(advertise.BOX_START) == 1
    # Footer "Explore" line links the page on other pages, not on itself.
    sitelinks.run(out, cfg["site"]["base_url"])
    mo = (out / "money.html").read_text("utf-8")
    assert '<a href="advertise.html">Advertise</a>' in mo.split('class="foot-explore"')[1]
    ad = (out / "advertise.html").read_text("utf-8")
    assert '<a href="advertise.html">' not in ad.split('class="foot-explore"')[1]

# A real sponsor hides our own box; contact uses the variable, then the config email.
with tempfile.TemporaryDirectory() as tmp:
    out = site(tmp, ["index.html", "index.ne.html"])
    advertise.make(out, cfg)
    c2 = copy.deepcopy(cfg)
    c2["monetization"]["sponsor"] = {"text": "Acme Nepal", "url": "https://example.com"}
    c2["monetization"]["contact_email"] = "ads@example.org"
    r = advertise.make(out, c2)
    assert r["home"] == 0 and advertise.BOX_START not in (out / "index.html").read_text("utf-8")
    assert not r["public"] and r["contact"].startswith("mailto:ads@example.org?subject=")
    assert "public enquiry" not in (out / "advertise.html").read_text("utf-8")
    os.environ["ADVERTISE_CONTACT_URL"] = "https://forms.example.org/ads"
    r = advertise.make(out, c2)
    assert r["contact"] == "https://forms.example.org/ads"
    assert 'href="https://forms.example.org/ads"' in (out / "advertise.html").read_text("utf-8")
    os.environ["ADVERTISE_CONTACT_URL"] = "javascript:alert(1)"
    assert advertise.make(out, c2)["contact"].startswith("mailto:"), "only https:// or mailto: from the variable"
    os.environ.pop("ADVERTISE_CONTACT_URL")

print("OK: advertise page (honest offer, turn-down list, contact fallbacks, home box only without a sponsor)")
