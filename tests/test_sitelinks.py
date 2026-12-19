"""Offline test for the footer "Explore" links and share-picture tags step. Run: python tests/test_sitelinks.py"""
import sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
import sitelinks  # noqa: E402

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>x</title>
<meta property="og:title" content="x">
</head>
<body><main id="main"><p>Story text</p></main>
<footer class="site-footer">
  <div class="wrap foot">
    <div class="foot-brand"><p>tag</p></div>
    <div>
    <p class="disclaimer">d</p>
    <p>own</p>
    </div>
  </div>
</footer>
</body>
</html>
"""
BASE = "https://example.org/newsnepal"

with tempfile.TemporaryDirectory() as d:
    out = Path(d)
    for name in ("index.html", "index.ne.html", "week.html", "week.ne.html", "topics.html", "digest.html"):
        (out / name).write_text(PAGE, "utf-8")
    (out / "rates.html").write_text(PAGE.replace("<head>", '<head><meta property="og:image" content="https://x/own.png">'), "utf-8")
    (out / "share").mkdir()
    (out / "share" / "index.html").write_text(PAGE, "utf-8")
    (out / "share" / "today.png").write_bytes(b"\x89PNG")
    (out / "fragment.html").write_text("<p>no head here</p>", "utf-8")

    r = sitelinks.run(out, BASE + "/")
    assert r["pages"] == 9 and r["changed"] == 8, r

    en = (out / "index.html").read_text("utf-8")
    # Footer links: only to pages that exist, inside the footer's text column, English to English.
    nav = en[en.index('class="foot-explore"'):]
    assert 'href="week.html"' in nav and 'href="topics.html"' in nav and 'href="digest.html"' in nav
    assert "rates-archive" not in nav, "no link to a page that does not exist"
    assert en.index('class="foot-explore"') < en.index("</footer>") and en.index("<p>own</p>") < en.index('class="foot-explore"')
    assert nav.index("</nav>") < nav.index("</div>\n  </div>\n</footer>"), "nav sits inside the text column"

    ne = (out / "index.ne.html").read_text("utf-8")
    assert 'href="week.ne.html"' in ne and 'href="week.html"' not in ne
    assert 'href="topics.html"' not in ne, "Nepali page never links to a missing Nepali twin or an English page"
    assert "थप हेर्नुहोस्" in ne and 'content="ne_NP"' in ne

    # A page never links to itself.
    wk = (out / "week.html").read_text("utf-8")
    assert 'href="week.html"' not in wk and 'href="topics.html"' in wk

    # Share tags: full URLs, picture only because share/today.png exists, existing tags kept.
    assert f'<meta property="og:url" content="{BASE}/index.html">' in en
    assert f'<meta property="og:image" content="{BASE}/share/today.png">' in en
    assert '<meta name="twitter:card" content="summary">' in en and 'og:site_name' in en
    assert en.count('property="og:title"') == 1
    rates = (out / "rates.html").read_text("utf-8")
    assert rates.count('property="og:image"') == 1 and "own.png" in rates

    # Owner tool pages in share/ get tags but no reader links; fragments untouched.
    sh = (out / "share" / "index.html").read_text("utf-8")
    assert "foot-explore" not in sh and f"{BASE}/share/index.html" in sh
    assert (out / "fragment.html").read_text("utf-8") == "<p>no head here</p>"

    # Home pages get WebSite + Organization structured data; other pages do not.
    import json, re
    def ld(page):
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
        return json.loads(m.group(1)) if m else None
    g = ld(en)["@graph"]
    site = next(x for x in g if x["@type"] == "WebSite")
    org = next(x for x in g if x["@type"] == "Organization")
    assert site["url"] == f"{BASE}/" and site["inLanguage"] == "en" and site["name"] == "News Nepal"
    assert "potentialAction" not in site, "no SearchAction: search is in-page only"
    assert org["url"] == f"{BASE}/" and "logo" not in org, "no logo link when logo-mark.svg is missing"
    gne = ld(ne)["@graph"]
    assert next(x for x in gne if x["@type"] == "WebSite")["url"] == f"{BASE}/index.ne.html"
    assert ld(wk) is None and ld(rates) is None, "only home pages"

    # Running twice changes nothing.
    snap = {p: p.read_bytes() for p in out.rglob("*.html")}
    r2 = sitelinks.run(out, BASE)
    assert r2["changed"] == 0 and all(p.read_bytes() == b for p, b in snap.items()), r2

# Logo linked when it exists; a page that already has WebSite data is left alone.
with tempfile.TemporaryDirectory() as d:
    out = Path(d)
    (out / "logo-mark.svg").write_text("<svg/>", "utf-8")
    (out / "index.html").write_text(PAGE, "utf-8")
    own = '<script type="application/ld+json">{"@type": "WebSite", "name": "own"}</script>'
    (out / "index.ne.html").write_text(PAGE.replace("</head>", own + "</head>"), "utf-8")
    sitelinks.run(out, BASE)
    en = (out / "index.html").read_text("utf-8")
    assert f'"logo": "{BASE}/logo-mark.svg"' in en
    assert (out / "index.ne.html").read_text("utf-8").count("application/ld+json") == 1

# Without the site address: no og:url / og:image (they must be absolute), still a twitter card and links.
with tempfile.TemporaryDirectory() as d:
    out = Path(d)
    (out / "index.html").write_text(PAGE, "utf-8")
    (out / "topics.html").write_text(PAGE, "utf-8")
    (out / "share").mkdir()
    (out / "share" / "today.png").write_bytes(b"\x89PNG")
    sitelinks.run(out, "")
    en = (out / "index.html").read_text("utf-8")
    assert "og:url" not in en and "og:image" not in en and "ld+json" not in en
    assert en.count('name="twitter:card"') == 1 and 'href="topics.html"' in en

# Without the share picture: no og:image.
with tempfile.TemporaryDirectory() as d:
    out = Path(d)
    (out / "index.html").write_text(PAGE, "utf-8")
    sitelinks.run(out, BASE)
    en = (out / "index.html").read_text("utf-8")
    assert "og:image" not in en and "og:url" in en and "foot-explore" not in en

print("sitelinks tests passed")
