"""More "<currency> to NPR today" pages: Japan, Kuwait, Oman, Bahrain and the UK.

Reads rates.json and rates-history.json from a built site folder (after scripts/build.py) and writes, in English and
Nepali, jpy-to-npr, kwd-to-npr, omr-to-npr, bhd-to-npr and gbp-to-npr with the same layout as the seven corridor
pages build.py makes (rate, amounts table, last 14 NRB days). It adds them to sitemap.xml, and links them from the
"Other currencies to NPR" list on the rates page and the seven existing corridor pages.

Why: many Nepalis work in these countries and build.py already reads their Nepal Rastra Bank rates; only the pages
were missing. A page is made only when Nepal Rastra Bank's own rate for that currency was read, so no page is ever
empty or shows a market rate; a missing currency is not linked either. Safe to run twice. Runs as its own workflow
step, before topics.py (which links to these pages), so it needs no change to build.py or config.json (another open
PR is changing them).

Run: python scripts/corridors.py --out public
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402
from build import corridor_page, page_file  # noqa: E402
from topics import add_to_sitemap  # noqa: E402

EXTRA = [
    {"code": "JPY", "country": "Japan", "country_ne": "जापान", "amounts": [1000, 10000, 50000, 100000, 200000]},
    {"code": "KWD", "country": "Kuwait", "country_ne": "कुवेत", "amounts": [10, 50, 100, 200, 500]},
    {"code": "OMR", "country": "Oman", "country_ne": "ओमान", "amounts": [10, 50, 100, 200, 500]},
    {"code": "BHD", "country": "Bahrain", "country_ne": "बहराइन", "amounts": [10, 50, 100, 200, 500]},
    {"code": "GBP", "country": "the United Kingdom", "country_ne": "बेलायत", "amounts": [100, 500, 1000, 2000, 5000]},
]


def _load(out: Path, name: str) -> dict:
    try:
        return json.loads((out / name).read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def link_from(page: Path, cfg: dict, lang: str) -> bool:
    """Swap the page's "Other currencies to NPR" list for one that includes the new pages."""
    if not page.exists():
        return False
    html = page.read_text("utf-8")
    here = page.name.split("-to-npr")[0].upper()
    others = dict(cfg, rates_page=dict(cfg.get("rates_page") or {}, corridors=[
        c for c in build.corridors(cfg) if c["code"] != here]))
    heading = re.escape(f'<h2>{build.CORRIDOR_TEXT[lang]["other"]}</h2>')
    new, n = re.subn(heading + r'<ul class="day-list">.*?</ul>',
                     lambda _: build.corridor_links_html(others, lang), html, count=1, flags=re.S)
    if n:
        page.write_text(new, "utf-8")
    return bool(n)


def make(out: Path, cfg: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    rates = _load(out, "rates.json").get("rates", [])
    history = _load(out, "rates-history.json").get("days", [])
    base = build.corridors(cfg)
    have = {c["code"] for c in base}
    nrb = {r["code"] for r in rates if r.get("src") == "nrb"}
    extra = [c for c in EXTRA if c["code"] in nrb and c["code"] not in have]
    full = copy.deepcopy(cfg)
    full.setdefault("rates_page", {})["corridors"] = base + extra
    pages, linked = [], 0
    for lang in build.LANGS:
        for c in extra:
            name = page_file(corridor_page(c["code"]), lang)
            (out / name).write_text(build.render_corridor(full, c, rates, now, lang, history), "utf-8")
            pages.append(name)
        if extra:
            for b in ["rates"] + [corridor_page(c["code"]) for c in base]:
                linked += link_from(out / page_file(b, lang), full, lang)
    added = add_to_sitemap(out, cfg["site"].get("base_url", ""), pages)
    print(f"  corridors: {', '.join(c['code'] for c in extra) or 'no extra currencies'}; {len(pages)} pages, "
          f"{added} sitemap entries added, linked from {linked} pages")
    return {"pages": pages, "linked": linked, "added": added}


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
