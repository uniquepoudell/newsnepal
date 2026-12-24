""""Advertise with News Nepal" page, so a business that wants to reach our readers knows what it can buy.

Writes, into a built site folder (after scripts/build.py and the other page steps, before sitelinks.py):
  advertise.html, advertise.ne.html   who the site is for, the sponsor spots that exist today, how sponsored items
                                      are labelled, which advertisers we turn down, and how to get in touch
and adds both pages to sitemap.xml. When no sponsor is set in config.json (monetization.sponsor.text), it also
puts a small, clearly ours "Sponsor this spot" box at the end of the home page sidebar (index.html,
index.ne.html) linking to the page. The box is replaced, never duplicated, if the step runs twice, and it never
appears while a real sponsor is shown.

Contact, first one set wins:
  1. repo variable ADVERTISE_CONTACT_URL (https:// form or booking page, or a mailto: link), passed in as env
  2. config.json monetization.contact_email (mailto:)
  3. a pre-filled GitHub issue on this repo (public, so the page says not to put private details in it); GitHub
     emails the owner about new issues, so an enquiry is never lost.

Rules kept here (autopilot/PLAYBOOK.md): no visitor or revenue numbers (the site has none to show; we say so and
offer real numbers on request), no prices (the owner agrees each deal and sends a Stripe invoice), no crypto
exchange or trading advertisers (illegal in Nepal), no hundi or unlicensed money transfer, migration agents only
with a current MARN. Runs as its own workflow step so it never needs changes to build.py (another open PR is
changing it).

Run: python scripts/advertise.py --out public
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402
from build import esc, page_file, page_shell  # noqa: E402

PAGE = "advertise"
DEFAULT_REPO = "uniquepoudell/newsnepal"
BOX_START, BOX_END = "<!-- advertise-box -->", "<!-- /advertise-box -->"

TEXT = {
    "en": {
        "title": "Advertise with News Nepal: sponsor Nepal money news and rupee rates",
        "desc": "Reach Nepalis in Nepal, Australia and the Gulf. Sponsor spots on News Nepal, a free English and "
                "Nepali site with daily Nepal Rastra Bank rupee rates, money news and Australia visa news.",
        "h1": "Advertise with News Nepal",
        "intro": "News Nepal is a free site in English and Nepali. It has today's Nepal Rastra Bank rupee rates, "
                 "pages for families who send money home, and Nepal money, crypto-education and Australia visa "
                 "news, updated every hour. It is made for Nepalis in Nepal and abroad, especially in Australia "
                 "and the Gulf.",
        "pages_h": "Pages your message can sit next to",
        "spots_h": "What you can sponsor",
        "spots": [
            "<b>Home page sponsor box</b> (English and Nepali home pages): one sponsor at a time, your short text "
            "and link.",
            "<b>Australia visa section sponsor box</b>, beside visa news for Nepali students and workers.",
            "<b>Topic page sponsor card</b>: one sponsor per topic, such as gold prices, NEPSE, remittance or student "
            "visa, shown among the stories.",
            "<b>Featured listing for registered migration agents</b> in the visa section. We check every MARN on "
            "the official register before listing.",
            "<b>Sponsored line in the daily \u201cToday in 60 seconds\u201d email</b>, once the email list opens.",
        ],
        "label_h": "How sponsored items look",
        "label": "Every paid item is marked \u201cSponsor\u201d or \u201cPaid listing\u201d, and its links are "
                 "tagged as sponsored for search engines. We never write news for pay, never change a story for "
                 "an advertiser, and never sell readers\u2019 data. No popups and no fake urgency.",
        "numbers_h": "Visitors and prices",
        "numbers": "The site is new and growing. We don\u2019t publish visitor numbers we can\u2019t back up: ask "
                   "us and we will tell you honestly what we have. Prices are agreed with each sponsor and paid by "
                   "invoice; short trial runs are welcome.",
        "no_h": "Who we turn down",
        "no": [
            "Crypto exchanges, trading apps or \u201csignals\u201d (crypto trading is not legal in Nepal).",
            "Hundi or any money transfer service that is not licensed (AUSTRAC registration in Australia, a "
            "Nepal Rastra Bank licence in Nepal).",
            "Migration agents without a current MARN, and anyone who promises visas or jobs.",
            "Gambling, payday loans, get-rich schemes and misleading claims.",
        ],
        "contact_h": "Get in touch",
        "contact_btn": "Ask about sponsoring",
        "contact_issue": "This opens a public enquiry on GitHub. Write only your business name, what you want to "
                         "promote and how to reach you back; please leave out anything private.",
        "box_h": "Sponsor this spot",
        "box_p": "Reach Nepalis in Nepal, Australia and the Gulf.",
        "box_link": "Advertise with us",
    },
    "ne": {
        "title": "News Nepal मा विज्ञापन: नेपाली पैसा समाचार र रुपैयाँ दर प्रायोजन गर्नुहोस्",
        "desc": "नेपाल, अस्ट्रेलिया र खाडीका नेपालीसम्म पुग्नुहोस्। राष्ट्र बैंकको दैनिक रुपैयाँ दर, अर्थ समाचार र "
                "अस्ट्रेलिया भिसा समाचार भएको निःशुल्क अंग्रेजी र नेपाली साइट News Nepal मा प्रायोजन ठाउँ।",
        "h1": "News Nepal मा विज्ञापन",
        "intro": "News Nepal अंग्रेजी र नेपालीमा निःशुल्क साइट हो। यहाँ नेपाल राष्ट्र बैंकको आजको रुपैयाँ दर, घर "
                 "पैसा पठाउने परिवारका लागि पेज, र नेपालको अर्थ, क्रिप्टो शिक्षा र अस्ट्रेलिया भिसा समाचार हरेक "
                 "घण्टा अपडेट हुन्छन्। यो नेपाल र विदेशमा, विशेषगरी अस्ट्रेलिया र खाडीमा रहेका नेपालीका लागि "
                 "बनाइएको हो।",
        "pages_h": "तपाईंको सन्देश देखिन सक्ने पेज",
        "spots_h": "के प्रायोजन गर्न सकिन्छ",
        "spots": [
            "<b>होम पेजको प्रायोजक बक्स</b> (अंग्रेजी र नेपाली होम पेज): एक पटकमा एउटा प्रायोजक, तपाईंको छोटो "
            "सन्देश र लिंक।",
            "<b>अस्ट्रेलिया भिसा खण्डको प्रायोजक बक्स</b>, नेपाली विद्यार्थी र कामदारका लागि भिसा समाचारको छेउमा।",
            "<b>विषय पेजको प्रायोजक कार्ड</b>: सुनको मूल्य, नेप्से, रेमिट्यान्स वा विद्यार्थी भिसा जस्ता हरेक विषयमा "
            "एउटा प्रायोजक, समाचारको बीचमा।",
            "<b>दर्ता भएका माइग्रेसन एजेन्टको विशेष सूची</b> भिसा खण्डमा। सूचीमा राख्नुअघि हामी हरेक MARN "
            "आधिकारिक रजिस्टरमा जाँच्छौं।",
            "<b>दैनिक \u201cआज ६० सेकेन्डमा\u201d इमेलमा प्रायोजित लाइन</b>, इमेल सूची सुरु भएपछि।",
        ],
        "label_h": "प्रायोजित सामग्री कस्तो देखिन्छ",
        "label": "हरेक सशुल्क सामग्रीमा \u201cप्रायोजक\u201d वा \u201cसशुल्क सूची\u201d लेखिन्छ, र त्यसका लिंक "
                 "सर्च इन्जिनका लागि प्रायोजित भनेर चिनाइन्छ। हामी पैसा लिएर समाचार लेख्दैनौं, विज्ञापनदाताका "
                 "लागि समाचार बदल्दैनौं, र पाठकको जानकारी बेच्दैनौं। पपअप र नक्कली हतार छैन।",
        "numbers_h": "पाठक संख्या र मूल्य",
        "numbers": "साइट नयाँ हो र बढ्दै छ। प्रमाण दिन नसकिने पाठक संख्या हामी प्रकाशित गर्दैनौं: सोध्नुहोस्, "
                   "हामीसँग जे छ इमानदारीसाथ भन्छौं। मूल्य हरेक प्रायोजकसँग सहमतिमा तय हुन्छ र बिल (इनभ्वाइस) "
                   "मार्फत तिरिन्छ; छोटो परीक्षण पनि स्वागत छ।",
        "no_h": "हामी कसको विज्ञापन लिँदैनौं",
        "no": [
            "क्रिप्टो एक्सचेन्ज, ट्रेडिङ एप वा \u201cसिग्नल\u201d (नेपालमा क्रिप्टो कारोबार कानुनी छैन)।",
            "हुन्डी वा इजाजत नभएको पैसा पठाउने सेवा (अस्ट्रेलियामा AUSTRAC दर्ता, नेपालमा राष्ट्र बैंकको इजाजत "
            "चाहिन्छ)।",
            "हाल मान्य MARN नभएका माइग्रेसन एजेन्ट, र भिसा वा जागिरको ग्यारेन्टी गर्ने जो कोही।",
            "जुवा, चर्को ब्याजका ऋण, छिटो धनी बनाउने योजना र भ्रामक दाबी।",
        ],
        "contact_h": "सम्पर्क गर्नुहोस्",
        "contact_btn": "प्रायोजनबारे सोध्नुहोस्",
        "contact_issue": "यसले GitHub मा सार्वजनिक सोधपुछ खोल्छ। आफ्नो व्यवसायको नाम, के प्रचार गर्न चाहनुहुन्छ र "
                         "फर्केर कसरी सम्पर्क गर्ने मात्र लेख्नुहोस्; निजी कुरा नलेख्नुहोस्।",
        "box_h": "यो ठाउँ प्रायोजन गर्नुहोस्",
        "box_p": "नेपाल, अस्ट्रेलिया र खाडीका नेपालीसम्म पुग्नुहोस्।",
        "box_link": "हामीसँग विज्ञापन गर्नुहोस्",
    },
}

# Reader pages an advertiser may want to sit beside; a link is written only when the page exists.
AUDIENCE_PAGES = [
    ("money", "Nepal money today: NRB rupee rates and money pages", "आजको नेपाल पैसा: राष्ट्र बैंक दर र पैसासम्बन्धी पेज"),
    ("aud-to-npr", "Australian dollar to Nepali rupee today", "आज अस्ट्रेलियाली डलरबाट नेपाली रुपैयाँ"),
    ("sar-to-npr", "Saudi riyal to Nepali rupee today", "आज साउदी रियालबाट नेपाली रुपैयाँ"),
    ("qar-to-npr", "Qatari riyal to Nepali rupee today", "आज कतारी रियालबाट नेपाली रुपैयाँ"),
    ("visa", "Australia visa news for Nepalis", "नेपालीका लागि अस्ट्रेलिया भिसा समाचार"),
    ("digest", "Today in 60 seconds (daily digest)", "आज ६० सेकेन्डमा (दैनिक सार)"),
    ("topics", "Money news by topic", "विषय अनुसार अर्थ समाचार"),
]


def contact_url(cfg: dict) -> tuple[str, bool]:
    """(link, is_public_issue). Only https:// or mailto: links are used from the variable."""
    env = os.environ.get("ADVERTISE_CONTACT_URL", "").strip()
    if env.startswith(("https://", "mailto:")):
        return env, False
    mail = ((cfg.get("monetization") or {}).get("contact_email") or "").strip()
    if mail and "@" in mail and " " not in mail:
        return f"mailto:{mail}?subject={quote('Advertising on News Nepal')}", False
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip() or DEFAULT_REPO
    body = ("Business name:\nWhat you want to promote:\nWhich spot (home page, visa section, agent listing, "
            "email):\nHow we can reach you back:\n")
    return (f"https://github.com/{repo}/issues/new?title={quote('Advertising enquiry')}&body={quote(body)}", True)


def has_sponsor(cfg: dict) -> bool:
    return bool(((cfg.get("monetization") or {}).get("sponsor") or {}).get("text", "").strip())


def body(out: Path, cfg: dict, lang: str) -> str:
    x = TEXT[lang]
    parts = [f'<h1>{x["h1"]}</h1><p>{x["intro"]}</p>']
    pages = []
    for base, en, ne in AUDIENCE_PAGES:
        href = page_file(base, lang)
        if (out / href).exists():
            pages.append(f'<li><a href="{href}">{esc(ne if lang == "ne" else en)}</a></li>')
    if pages:
        parts.append(f'<h2>{x["pages_h"]}</h2><ul>{"".join(pages)}</ul>')
    parts.append(f'<h2>{x["spots_h"]}</h2><ul>{"".join(f"<li>{s}</li>" for s in x["spots"])}</ul>')
    parts.append(f'<h2>{x["label_h"]}</h2><p>{x["label"]}</p>')
    parts.append(f'<h2>{x["numbers_h"]}</h2><p>{x["numbers"]}</p>')
    parts.append(f'<h2>{x["no_h"]}</h2><ul>{"".join(f"<li>{esc(s)}</li>" for s in x["no"])}</ul>')
    url, public = contact_url(cfg)
    note = f'<p class="muted small">{x["contact_issue"]}</p>' if public else ""
    parts.append(f'<h2>{x["contact_h"]}</h2><p><a class="btn" href="{esc(url)}" rel="noopener">'
                 f'{x["contact_btn"]}</a></p>{note}')
    return f'<main id="main" class="wrap prose">{"".join(parts)}</main>'


def render(out: Path, cfg: dict, lang: str) -> str:
    x, s = TEXT[lang], cfg["site"]
    return page_shell(cfg, lang, PAGE, f'{x["title"]} | {s["title"]}', body(out, cfg, lang), description=x["desc"])


def home_box(lang: str) -> str:
    x = TEXT[lang]
    return (f'{BOX_START}<section class="box advertise"><h3>{x["box_h"]}</h3><p>{x["box_p"]}</p>'
            f'<p><a href="{page_file(PAGE, lang)}">{x["box_link"]} →</a></p></section>{BOX_END}')


def add_home_box(out: Path, cfg: dict) -> int:
    """Put the box last in the home page sidebar, only while no sponsor is set. Returns pages changed."""
    done = 0
    for lang in build.LANGS:
        f = out / page_file("index", lang)
        if not f.exists():
            continue
        html = f.read_text("utf-8")
        if BOX_START in html and BOX_END in html:
            a = html.index(BOX_START)
            html = html[:a] + html[html.index(BOX_END) + len(BOX_END):]
        if not has_sponsor(cfg) and '<aside class="side">' in html:
            a = html.index('<aside class="side">')
            end = html.find("</aside>", a)
            if end != -1:
                html = html[:end] + home_box(lang) + html[end:]
                done += 1
        f.write_text(html, "utf-8")
    return done


def _add_to_sitemap(out: Path, base: str, pages: list[str]) -> int:
    sm = out / "sitemap.xml"
    if not base or not sm.exists():
        return 0
    text = sm.read_text("utf-8")
    if "</urlset>" not in text:
        return 0
    new = [p for p in pages if f"/{p}</loc>" not in text]
    urls = "".join(f"<url><loc>{esc(base + '/' + p)}</loc></url>" for p in new)
    sm.write_text(text.replace("</urlset>", urls + "</urlset>"), "utf-8")
    return len(new)


def make(out: Path, cfg: dict) -> dict:
    pages = []
    for lang in build.LANGS:
        name = page_file(PAGE, lang)
        (out / name).write_text(render(out, cfg, lang), "utf-8")
        pages.append(name)
    added = _add_to_sitemap(out, cfg["site"].get("base_url", "").rstrip("/"), pages)
    home = add_home_box(out, cfg)
    url, public = contact_url(cfg)
    kind = "public GitHub issue" if public else ("email" if url.startswith("mailto:") else "contact page")
    print(f"  advertise: {len(pages)} pages, {added} sitemap entries added, home box on {home} pages, "
          f"contact by {kind}")
    return {"pages": pages, "home": home, "contact": url, "public": public}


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
