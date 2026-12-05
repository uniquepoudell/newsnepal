"""Offline test for the add-to-home-screen / offline reading step. Run: python tests/test_pwa.py"""
import json, struct, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
import pwa  # noqa: E402

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="theme-color" content="#c8102e">
<title>x</title>
</head>
<body><p>Story quotes </body> in text</p>
</body>
</html>
"""

with tempfile.TemporaryDirectory() as d:
    out = Path(d)
    (out / "index.html").write_text(PAGE, "utf-8")
    (out / "rates.ne.html").write_text(PAGE.replace('<meta name="theme-color" content="#c8102e">\n', ""), "utf-8")
    (out / "share").mkdir()
    (out / "share" / "index.html").write_text(PAGE, "utf-8")
    (out / "fragment.html").write_text("<p>no head here</p>", "utf-8")

    r = pwa.run(out)
    assert r == {"pages": 5, "changed": 3}, r   # offline.html is written already linked; fragment skipped

    # Manifest: valid JSON, relative scope and start page, every icon file present in the site folder.
    m = json.loads((out / "manifest.webmanifest").read_text("utf-8"))
    assert m["scope"] == "./" and m["start_url"].startswith("./") and m["display"] == "standalone"
    for icon in m["icons"]:
        assert (out / icon["src"]).exists(), icon
    assert any(i.get("purpose") == "maskable" for i in m["icons"])

    # PNG icons are the sizes the manifest says.
    for name, size in (("icon-192.png", 192), ("icon-512.png", 512), ("icon-maskable-512.png", 512)):
        head = (out / name).read_bytes()[:24]
        assert head[:8] == b"\x89PNG\r\n\x1a\n", name
        assert struct.unpack(">II", head[16:24]) == (size, size), name

    # Service worker: network first, own site only, offline fallback, cache trimmed.
    sw = (out / "sw.js").read_text("utf-8")
    assert "fetch(req)" in sw and "url.origin !== self.location.origin" in sw and "./offline.html" in sw
    assert f'const CACHE = "{pwa.CACHE_VERSION}"' in sw and f"const MAX = {pwa.MAX_ENTRIES}" in sw
    assert 'req.method !== "GET"' in sw

    # Offline page: both languages, not indexed.
    off = (out / "offline.html").read_text("utf-8")
    assert "You are offline" in off and "register('sw.js')" in off and "अफलाइन" in off and 'name="robots" content="noindex"' in off

    # Top-level page: links in the head, register script before the last </body>, once.
    top = (out / "index.html").read_text("utf-8")
    assert top.count('rel="manifest" href="manifest.webmanifest"') == 1
    assert 'rel="apple-touch-icon" href="icon-192.png"' in top
    assert top.count("register('sw.js')") == 1
    assert top.index("register('sw.js')") > top.index("in text</p>")
    assert top.count('name="theme-color"') == 1

    # A page without theme colour gets one.
    ne = (out / "rates.ne.html").read_text("utf-8")
    assert ne.count('name="theme-color"') == 1 and "manifest.webmanifest" in ne

    # One folder down: paths go back up to the site root.
    sub = (out / "share" / "index.html").read_text("utf-8")
    assert 'href="../manifest.webmanifest"' in sub and "register('../sw.js')" in sub

    # A file with no <head> is left alone.
    assert (out / "fragment.html").read_text("utf-8") == "<p>no head here</p>"

    # Running again changes nothing.
    before = {p: p.read_bytes() for p in out.rglob("*.html")}
    r2 = pwa.run(out)
    assert r2["changed"] == 0, r2
    assert all(p.read_bytes() == b for p, b in before.items())

# The icons are small enough to add to the repo and the site.
for name in ("icon-192.png", "icon-512.png", "icon-maskable-512.png"):
    assert (ROOT / "static" / name).stat().st_size < 20_000, name

print("OK: pwa (manifest, service worker, offline page, page links, idempotent)")
