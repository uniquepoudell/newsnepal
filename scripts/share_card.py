"""Daily share card: a square "Today in Nepal money" picture plus ready-to-paste captions.

Reads rates.json and items.json from a built site folder and writes:
  share/today.png     1080x1080 picture (needs Pillow; skipped without it)
  share/today.txt     English caption
  share/today.ne.txt  Nepali caption
  share/index.html    a small page for the owner to grab the picture and captions

Nothing is ever posted automatically. Only rates the build actually read are shown, and the
source (Nepal Rastra Bank or market rates) is printed on the card.

Run: python scripts/share_card.py --out public
"""
from __future__ import annotations

import argparse
import html
import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NPT = timezone(timedelta(hours=5, minutes=45))

# Currencies Nepalis abroad send home from, in card order.
CODES = [
    ("AUD", "Australia", "अस्ट्रेलिया"),
    ("USD", "USA", "अमेरिका"),
    ("SAR", "Saudi Arabia", "साउदी अरब"),
    ("QAR", "Qatar", "कतार"),
    ("AED", "UAE", "यूएई"),
    ("MYR", "Malaysia", "मलेसिया"),
    ("KRW", "South Korea", "दक्षिण कोरिया"),
]

FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
BOLD_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _load(out: Path, name: str) -> dict:
    p = out / name
    try:
        return json.loads(p.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def pick_rates(rates: list[dict]) -> list[dict]:
    by = {str(r.get("code", "")).upper(): r for r in rates}
    out = []
    for code, country, country_ne in CODES:
        r = by.get(code)
        if not r or not r.get("buy"):
            continue
        out.append({"code": code, "country": country, "country_ne": country_ne,
                    "unit": int(r.get("unit") or 1), "buy": float(r["buy"]),
                    "sell": float(r.get("sell") or 0), "src": r.get("src", ""), "date": r.get("date", "")})
    return out


def pick_headlines(items: list[dict], n: int = 3) -> list[dict]:
    """Newest Nepal stories first, then any others, one per publisher where possible."""
    def newest(xs):
        return sorted(xs, key=lambda i: i.get("published") or "", reverse=True)
    pool = newest([i for i in items if i.get("category") == "nepal"]) + \
        newest([i for i in items if i.get("category") != "nepal"])
    out, seen_src, seen_title = [], set(), set()
    for strict in (True, False):
        for it in pool:
            t = (it.get("title") or "").strip()
            if not t or t.lower() in seen_title or not it.get("link"):
                continue
            if strict and it.get("source") in seen_src:
                continue
            out.append(it)
            seen_src.add(it.get("source"))
            seen_title.add(t.lower())
            if len(out) == n:
                return out
    return out


def source_label(rates: list[dict], lang: str) -> str:
    if rates and all(r["src"] == "nrb" for r in rates):
        return "Nepal Rastra Bank" if lang == "en" else "नेपाल राष्ट्र बैंक"
    return "market rates (NRB not available)" if lang == "en" else "बजार दर (राष्ट्र बैंकको दर उपलब्ध छैन)"


def rate_day(rates: list[dict], built: datetime) -> str:
    d = next((r["date"] for r in rates if r.get("date")), "")
    return d or built.astimezone(NPT).strftime("%Y-%m-%d")


def _fmt(x: float) -> str:
    return f"{x:,.2f}"


def caption(rates: list[dict], heads: list[dict], day: str, site_url: str, lang: str) -> str:
    lines = []
    if lang == "en":
        lines.append(f"Today in Nepal money ({day})")
        if rates:
            lines.append("")
            lines.append(f"Exchange rates, buying, from {source_label(rates, 'en')}:")
            for r in rates:
                lines.append(f"{r['unit']} {r['code']} = Rs {_fmt(r['buy'])}")
        if heads:
            lines.append("")
            lines.append("Top stories:")
            for h in heads:
                lines.append(f"- {h['title']} ({h.get('source', '')})")
        lines.append("")
        lines.append(f"All rates and news: {site_url}")
        lines.append("News and information only, not financial advice.")
    else:
        lines.append(f"आजको नेपाल पैसा समाचार ({day})")
        if rates:
            lines.append("")
            lines.append(f"विदेशी मुद्रा खरिद दर, स्रोत: {source_label(rates, 'ne')}:")
            for r in rates:
                lines.append(f"{r['country_ne']}: {r['unit']} {r['code']} = रु {_fmt(r['buy'])}")
        if heads:
            lines.append("")
            lines.append("मुख्य समाचार:")
            for h in heads:
                lines.append(f"- {h.get('title_ne') or h['title']} ({h.get('source', '')})")
        lines.append("")
        lines.append(f"सबै दर र समाचार: {site_url}")
        lines.append("समाचार र जानकारी मात्र, वित्तीय सल्लाह होइन।")
    return "\n".join(lines) + "\n"


def _font(paths: list[str], size: int):
    from PIL import ImageFont
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def _wrap(draw, text: str, font, width: int, max_lines: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=font) <= width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
        if len(lines) == max_lines:
            break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines and " ".join(lines) != " ".join(words):
        last = lines[-1]
        while last and draw.textlength(last + "…", font=font) > width:
            last = last[:-1]
        lines[-1] = last.rstrip() + "…"
    return lines


def render_png(rates: list[dict], heads: list[dict], day: str, site_label: str) -> bytes | None:
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    import io
    W = H = 1080
    img = Image.new("RGB", (W, H), (12, 28, 54))
    d = ImageDraw.Draw(img)
    # Soft diagonal band for colour, drawn not copied.
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(12 + 18 * t), int(28 + 30 * t), int(54 + 40 * t)))
    d.rectangle([0, 0, W, 14], fill=(220, 20, 60))
    pad = 64
    big, mid, small, tiny = _font(BOLD_PATHS, 58), _font(BOLD_PATHS, 34), _font(FONT_PATHS, 30), _font(FONT_PATHS, 24)
    d.text((pad, 52), "Today in Nepal money", font=big, fill=(255, 255, 255))
    d.text((pad, 128), day, font=small, fill=(255, 196, 0))
    y = 196
    if rates:
        d.text((pad, y), f"Buying rate · {source_label(rates, 'en')}", font=tiny, fill=(170, 190, 220))
        y += 42
        col_w = (W - 2 * pad) // 2
        for i, r in enumerate(rates):
            cx = pad + (i % 2) * col_w
            cy = y + (i // 2) * 70
            d.rounded_rectangle([cx, cy, cx + col_w - 16, cy + 58], radius=12, fill=(20, 44, 80), outline=(60, 90, 140))
            d.text((cx + 16, cy + 12), f"{r['unit']} {r['code']}", font=mid, fill=(255, 196, 0))
            val = f"Rs {_fmt(r['buy'])}"
            vw = d.textlength(val, font=mid)
            d.text((cx + col_w - 32 - vw, cy + 12), val, font=mid, fill=(255, 255, 255))
        y += ((len(rates) + 1) // 2) * 70 + 24
    if heads:
        d.text((pad, y), "Top stories", font=mid, fill=(255, 255, 255))
        y += 52
        for h in heads:
            if y > H - 170:
                break
            lines = _wrap(d, h["title"], small, W - 2 * pad - 28, 2)
            d.ellipse([pad, y + 12, pad + 12, y + 24], fill=(220, 20, 60))
            for ln in lines:
                d.text((pad + 28, y), ln, font=small, fill=(235, 240, 250))
                y += 38
            d.text((pad + 28, y), h.get("source", ""), font=tiny, fill=(150, 170, 200))
            y += 44
    d.line([(pad, H - 112), (W - pad, H - 112)], fill=(60, 90, 140), width=2)
    d.text((pad, H - 92), site_label, font=mid, fill=(255, 255, 255))
    d.text((pad, H - 48), "News and information only, not financial advice.", font=tiny, fill=(150, 170, 200))
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def render_page(en: str, ne: str, day: str, has_png: bool) -> str:
    pic = ('<p><a href="today.png" download><img src="today.png" width="540" height="540" '
           'alt="Today in Nepal money share card"></a></p><p><a href="today.png" download>Download picture</a></p>'
           if has_png else "<p>No picture this build (Pillow not installed).</p>")
    box = lambda label, txt, i: (f'<h2>{label}</h2><textarea id="c{i}" rows="14" readonly>{html.escape(txt)}</textarea>'
                                 f'<p><button type="button" data-copy="c{i}">Copy</button></p>')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Share card {html.escape(day)} | News Nepal</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:640px;margin:0 auto;padding:16px;background:#fff;color:#111}}
img{{max-width:100%;height:auto;border-radius:8px}}textarea{{width:100%;box-sizing:border-box;font:inherit}}
@media(prefers-color-scheme:dark){{body{{background:#0c1c36;color:#eee}}textarea{{background:#111;color:#eee}}}}</style>
</head><body><h1>Today in Nepal money: {html.escape(day)}</h1>
<p>A picture and captions for Facebook, Viber or TikTok. Nothing here is posted automatically.
<a href="../index.html">Back to News Nepal</a></p>
<p>Weekend post: <a href="../week.html">This week in Nepal money</a> (captions: <a href="week.txt">English</a>, <a href="week.ne.txt">नेपाली</a>).</p>
{pic}{box("English caption", en, 1)}{box("नेपाली क्याप्सन", ne, 2)}
<script>document.querySelectorAll('[data-copy]').forEach(b=>b.onclick=()=>{{const t=document.getElementById(b.dataset.copy);
t.select();(navigator.clipboard?navigator.clipboard.writeText(t.value):Promise.reject()).then(()=>b.textContent='Copied',()=>document.execCommand('copy'))}})</script>
</body></html>
"""


def make(out: Path, site_url: str = "", built: datetime | None = None) -> dict:
    built = built or datetime.now(timezone.utc)
    rates = pick_rates(_load(out, "rates.json").get("rates", []))
    heads = pick_headlines(_load(out, "items.json").get("items", []))
    day = rate_day(rates, built)
    site_url = (site_url or "https://uniquepoudell.github.io/newsnepal").rstrip("/") + "/"
    label = site_url.split("://", 1)[-1].rstrip("/")
    share = out / "share"
    share.mkdir(parents=True, exist_ok=True)
    en, ne = caption(rates, heads, day, site_url, "en"), caption(rates, heads, day, site_url, "ne")
    (share / "today.txt").write_text(en, "utf-8")
    (share / "today.ne.txt").write_text(ne, "utf-8")
    png = render_png(rates, heads, day, label)
    if png:
        (share / "today.png").write_bytes(png)
    (share / "index.html").write_text(render_page(en, ne, day, bool(png)), "utf-8")
    print(f"  share card: {len(rates)} rates, {len(heads)} headlines, picture {'%d KB' % (len(png) // 1024) if png else 'skipped'}")
    return {"rates": rates, "headlines": heads, "day": day, "png": bool(png)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "public"))
    args = ap.parse_args()
    make(Path(args.out), os.environ.get("SITE_BASE_URL", ""))


if __name__ == "__main__":
    main()
