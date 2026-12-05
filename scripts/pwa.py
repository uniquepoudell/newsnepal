"""Add-to-home-screen and offline reading (a small PWA), applied to the finished site folder.

Runs last, after build.py, share_card.py, weekly.py and topics.py, and writes into the site folder:
  manifest.webmanifest   name, colours and icons, so phones offer "Add to Home screen" / "Install"
  sw.js                  a small service worker: always tries the network first (the site changes every hour,
                         so readers never get an old page while online) and keeps the last copies of the pages
                         and pictures they opened, so they can still read them with no signal
  offline.html           shown when a page was never opened before and there is no connection (English + Nepali)
and adds to every HTML page, once: a manifest link, an Apple touch icon and a one-line script that registers
the service worker. Paths are relative, so it works under /newsnepal/ on GitHub Pages, on an own domain and on
an IPFS gateway. Pages keep working with JavaScript off; the service worker only adds to them.

Runs as its own workflow step so it never needs changes to build.py.

Run: python scripts/pwa.py --out public
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

THEME = "#c8102e"
CACHE_VERSION = "nn-v1"   # bump to drop every reader's saved copies (for example after a big redesign)
MAX_ENTRIES = 80          # saved pages and pictures per reader; oldest dropped first
MARK = "<!-- pwa -->"     # marks a page already done, so running twice changes nothing

MANIFEST = {
    "name": "News Nepal",
    "short_name": "News Nepal",
    "description": "Nepal money news, NRB exchange rates and Australia visa updates, collected every hour.",
    "lang": "en",
    "start_url": "./index.html?source=homescreen",
    "scope": "./",
    "display": "standalone",
    "background_color": "#ffffff",
    "theme_color": THEME,
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        {"src": "logo-mark.svg", "sizes": "any", "type": "image/svg+xml"},
    ],
    "shortcuts": [
        {"name": "Exchange rates today", "short_name": "Rates", "url": "./rates.html?source=shortcut"},
        {"name": "AUD to NPR", "short_name": "AUD to NPR", "url": "./aud-to-npr.html?source=shortcut"},
        {"name": "Australia visa news", "short_name": "Visa", "url": "./visa.html?source=shortcut"},
    ],
}

SW = """// News Nepal service worker (made by scripts/pwa.py). Network first, saved copy when offline.
const CACHE = "%(version)s";
const MAX = %(max)d;
const CORE = ["./", "./index.html", "./offline.html", "./style.css", "./app.js", "./logo-mark.svg"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).catch(() => {}).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

async function trim(cache) {
  const keys = await cache.keys();
  for (let i = 0; i < keys.length - MAX; i++) await cache.delete(keys[i]);
}

self.addEventListener("fetch", e => {
  const req = e.request;
  const url = new URL(req.url);
  // Only this site's own files. Feeds, ads, payment pages and other sites go straight to the network.
  if (req.method !== "GET" || url.origin !== self.location.origin) return;
  const key = url.pathname;   // ignore ?source=... so one saved copy serves every link to a page
  e.respondWith(fetch(req).then(res => {
    if (res.ok && res.type === "basic") {
      const copy = res.clone();
      caches.open(CACHE).then(c => c.put(key, copy).then(() => trim(c))).catch(() => {});
    }
    return res;
  }).catch(async () => {
    const hit = await caches.match(key) || await caches.match(req);
    if (hit) return hit;
    if (req.mode === "navigate") return (await caches.match("./offline.html")) || Response.error();
    return Response.error();
  }));
});
"""

OFFLINE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>You are offline · News Nepal</title>
<meta name="robots" content="noindex">
<meta name="theme-color" content="%(theme)s">
<style>
body{margin:0;font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:#fff;color:#1a1a1a}
main{max-width:34rem;margin:0 auto;padding:3rem 16px;text-align:center}
img{width:72px;height:72px}
h1{font-size:1.4rem;margin:1rem 0 .5rem}
a{color:%(theme)s}
@media (prefers-color-scheme:dark){body{background:#111;color:#eee}a{color:#ff6b81}}
</style>
</head>
<body>
<main>
<img src="logo-mark.svg" alt="" width="72" height="72">
<h1>You are offline</h1>
<p>This page has not been saved on your phone yet. Pages you opened before still work with no signal.</p>
<h1 lang="ne">तपाईं अफलाइन हुनुहुन्छ</h1>
<p lang="ne">यो पेज अझै तपाईंको फोनमा सेभ भएको छैन। पहिले खोलेका पेजहरू इन्टरनेट नहुँदा पनि खुल्छन्।</p>
<p><a href="index.html">Home · गृहपृष्ठ</a> · <a href="rates.html">Rates · विनिमय दर</a></p>
</main>
</body>
</html>
"""


def prefix_for(page: Path, out: Path) -> str:
    """Relative path from a page back to the site root ('' at the top, '../' one folder down)."""
    depth = len(page.relative_to(out).parts) - 1
    return "../" * depth


def head_tags(prefix: str) -> str:
    return (f'{MARK}<link rel="manifest" href="{prefix}manifest.webmanifest">'
            f'<link rel="apple-touch-icon" href="{prefix}icon-192.png">')


def body_script(prefix: str) -> str:
    return ("<script>if('serviceWorker' in navigator)addEventListener('load',function(){"
            f"navigator.serviceWorker.register('{prefix}sw.js').catch(function(){{}})}})</script>")


def add_to_page(html: str, prefix: str) -> str:
    """Add the manifest link, touch icon and service worker line to one page. Leaves done pages alone."""
    if MARK in html or "</head>" not in html.lower():
        return html
    if 'name="theme-color"' not in html:
        html = re.sub(r"</head>", f'<meta name="theme-color" content="{THEME}">\n</head>', html, count=1,
                      flags=re.IGNORECASE)
    html = re.sub(r"</head>", head_tags(prefix) + "\n</head>", html, count=1, flags=re.IGNORECASE)
    if re.search(r"</body>", html, re.IGNORECASE):
        # last </body> on the page, in case a story summary quotes the tag
        idx = html.lower().rfind("</body>")
        html = html[:idx] + body_script(prefix) + "\n" + html[idx:]
    else:
        html += body_script(prefix) + "\n"
    return html


def run(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.webmanifest").write_text(json.dumps(MANIFEST, ensure_ascii=False, indent=1), "utf-8")
    (out / "sw.js").write_text(SW % {"version": CACHE_VERSION, "max": MAX_ENTRIES}, "utf-8")
    (out / "offline.html").write_text(add_to_page(OFFLINE % {"theme": THEME}, ""), "utf-8")
    # The icons live in static/ and build.py copies them; copy them here too so this step works on its own.
    for name in ("icon-192.png", "icon-512.png", "icon-maskable-512.png", "logo-mark.svg"):
        src, dst = ROOT / "static" / name, out / name
        if src.exists() and not dst.exists():
            dst.write_bytes(src.read_bytes())
    pages = changed = 0
    for page in sorted(out.rglob("*.html")):
        pages += 1
        html = page.read_text("utf-8", errors="replace")
        new = add_to_page(html, prefix_for(page, out))
        if new != html:
            page.write_text(new, "utf-8")
            changed += 1
    return {"pages": pages, "changed": changed}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="public", help="the built site folder")
    a = ap.parse_args(argv)
    r = run(Path(a.out))
    print(f"pwa: manifest, service worker and offline page written; {r['changed']} of {r['pages']} pages linked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
