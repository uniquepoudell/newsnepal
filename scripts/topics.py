"""Topic pages for search: one page per subject people look up, built from the finished site folder.

Reads items.json and visa-items.json from a built site folder (after scripts/build.py) and writes:
  topic-<id>.html, topic-<id>.ne.html   a page per topic (NEPSE, Nepal Rastra Bank, remittance, IPO, Bitcoin,
                                        Australian student visa) with its own title, description, intro
                                        paragraph, matching stories (link out with publisher credit) and
                                        links to the site's own tools
  topics.html, topics.ne.html           the list of topics
and adds the pages that have enough stories to sitemap.xml. A page with fewer than MIN_STORIES stories is still
written (so links never break) but marked noindex and left out of the sitemap, so search engines never see a
thin page.

Sponsors: config.json monetization.topic_sponsors maps a topic id to {"text": ..., "url": "https://..."} (optional
"text_ne"). A set sponsor shows as one card, labelled "Sponsor", as a full-width row after the fourth story, with its link tagged
rel="sponsored". Without one, topic pages that have enough stories carry a small "Sponsor this topic" box linking
to advertise.html. Bitcoin never takes a sponsor (crypto trading is illegal in Nepal).

Search engines rank pages, not one long home page, so each topic gets a stable address of its own. Runs as its
own workflow step so it never needs changes to build.py.

Run: python scripts/topics.py --out public
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402  (page shell, story cards and helpers shared with the main site)
from build import esc, page_file, page_shell  # noqa: E402

MIN_STORIES = 3
MAX_STORIES = 30
SPONSOR_AFTER = 4            # a sponsor card follows this many stories
NO_SPONSOR = {"bitcoin"}     # topics that never sell a spot, whatever config.json says
# Pages corridors.py makes only when Nepal Rastra Bank's rate was read; linked only when the file exists.
OPTIONAL_TOOLS = {"jpy-to-npr", "kwd-to-npr", "omr-to-npr", "bhd-to-npr", "gbp-to-npr"}

# Each topic: which saved stories file it reads, an optional category filter, and the words that match it
# (English and Nepali, matched on title + summary, whole words for Latin text).
TOPICS = [
    {
        "id": "nepse", "file": "items.json", "cat": "nepal",
        "words": ["nepse", "share market", "stock market", "sensitive index", "शेयर बजार", "सेयर बजार", "नेप्से"],
        "en": {"name": "NEPSE and the share market",
               "title": "NEPSE news today: Nepal share market updates",
               "desc": "The latest NEPSE and Nepal share market news from Nepali business publishers, collected every hour with links to the full stories.",
               "intro": "News about the Nepal Stock Exchange (NEPSE): index moves, listed companies, brokers and "
                        "rules from the Securities Board of Nepal. We collect the stories every hour and link to the "
                        "publisher for the full article. This is news, not investment advice."},
        "ne": {"name": "नेप्से र शेयर बजार",
               "title": "नेप्से समाचार: नेपाल शेयर बजारका ताजा खबर",
               "desc": "नेपाली व्यावसायिक सञ्चारमाध्यमका नेप्से र शेयर बजारका ताजा समाचार, हरेक घण्टा संकलन, पूरा समाचारको लिंकसहित।",
               "intro": "नेपाल स्टक एक्सचेन्ज (नेप्से) सम्बन्धी समाचार: परिसूचकको उतारचढाव, सूचीकृत कम्पनी, ब्रोकर र "
                        "धितोपत्र बोर्डका नियम। हामी हरेक घण्टा समाचार संकलन गर्छौं र पूरा समाचारका लागि प्रकाशकको लिंक दिन्छौं। "
                        "यो समाचार मात्र हो, लगानी सल्लाह होइन।"},
        "tools": ["rates", "week"],
    },
    {
        "id": "nrb", "file": "items.json", "cat": "",
        "words": ["nepal rastra bank", "nrb", "monetary policy", "central bank of nepal", "राष्ट्र बैंक", "मौद्रिक नीति"],
        "en": {"name": "Nepal Rastra Bank (NRB)",
               "title": "Nepal Rastra Bank news: NRB policy, rates and rules",
               "desc": "The latest news about Nepal Rastra Bank: monetary policy, interest rates, bank rules and foreign exchange, collected every hour.",
               "intro": "News about Nepal Rastra Bank, the central bank: monetary policy, interest rates, rules for "
                        "banks and money transfer companies, and foreign exchange. For today's official exchange rates, "
                        "see our NRB rates page."},
        "ne": {"name": "नेपाल राष्ट्र बैंक",
               "title": "नेपाल राष्ट्र बैंक समाचार: मौद्रिक नीति, दर र नियम",
               "desc": "नेपाल राष्ट्र बैंकका ताजा समाचार: मौद्रिक नीति, ब्याजदर, बैंकका नियम र विदेशी विनिमय, हरेक घण्टा संकलन।",
               "intro": "केन्द्रीय बैंक नेपाल राष्ट्र बैंकसम्बन्धी समाचार: मौद्रिक नीति, ब्याजदर, बैंक र रेमिट कम्पनीका नियम, "
                        "र विदेशी विनिमय। आजको आधिकारिक विनिमय दरका लागि हाम्रो राष्ट्र बैंक दर पेज हेर्नुहोस्।"},
        "tools": ["rates", "week"],
    },
    {
        "id": "remittance", "file": "items.json", "cat": "",
        "words": ["remittance", "remittances", "remit", "foreign employment", "रेमिट्यान्स", "विप्रेषण", "वैदेशिक रोजगार"],
        "en": {"name": "Remittance",
               "title": "Nepal remittance news: money sent home and foreign employment",
               "desc": "The latest news on remittance to Nepal and foreign employment: inflows, rules, transfer services and workers abroad, collected every hour.",
               "intro": "News about the money Nepalis abroad send home, and about foreign employment: monthly inflows, "
                        "rules for money transfer companies, and workers in the Gulf, Malaysia, Korea and Australia. "
                        "Our rate pages show what each currency is worth in rupees today."},
        "ne": {"name": "रेमिट्यान्स",
               "title": "नेपाल रेमिट्यान्स समाचार: स्वदेश पठाइएको पैसा र वैदेशिक रोजगार",
               "desc": "नेपालमा आउने रेमिट्यान्स र वैदेशिक रोजगारका ताजा समाचार: आप्रवाह, नियम, रेमिट सेवा र विदेशमा रहेका कामदार।",
               "intro": "विदेशमा रहेका नेपालीले घर पठाउने पैसा र वैदेशिक रोजगारसम्बन्धी समाचार: मासिक आप्रवाह, रेमिट "
                        "कम्पनीका नियम, र खाडी, मलेसिया, कोरिया र अस्ट्रेलियामा रहेका कामदार। हाम्रा दर पेजले आज हरेक "
                        "मुद्राको रुपैयाँमा मूल्य देखाउँछन्।"},
        "tools": ["aud-to-npr", "sar-to-npr", "qar-to-npr", "aed-to-npr", "myr-to-npr", "krw-to-npr",
                  "jpy-to-npr", "kwd-to-npr", "omr-to-npr", "bhd-to-npr", "gbp-to-npr", "rates"],
    },
    {
        "id": "ipo", "file": "items.json", "cat": "nepal",
        "words": ["ipo", "ipos", "fpo", "right share", "rights share", "आईपीओ", "आइपीओ", "हकप्रद", "सेयर निष्कासन"],
        "en": {"name": "IPOs and share issues",
               "title": "IPO news Nepal: new share issues and results",
               "desc": "The latest IPO, FPO and right share news in Nepal, collected every hour with links to the full stories.",
               "intro": "News about new share issues in Nepal: IPOs, FPOs and right shares, when they open and close, and "
                        "allotment results. Check results only on the official CDSC result site or your broker's site, "
                        "and never give your BOID, password or PIN to anyone who messages you."},
        "ne": {"name": "आईपीओ र सेयर निष्कासन",
               "title": "आईपीओ समाचार नेपाल: नयाँ सेयर निष्कासन र नतिजा",
               "desc": "नेपालका आईपीओ, एफपीओ र हकप्रद सेयरका ताजा समाचार, हरेक घण्टा संकलन, पूरा समाचारको लिंकसहित।",
               "intro": "नेपालमा नयाँ सेयर निष्कासनका समाचार: आईपीओ, एफपीओ र हकप्रद सेयर, खुल्ने र बन्द हुने मिति, र "
                        "बाँडफाँटको नतिजा। नतिजा सिडिएससीको आधिकारिक साइट वा आफ्नो ब्रोकरको साइटमा मात्र हेर्नुहोस्, र "
                        "सन्देश पठाउने कसैलाई पनि आफ्नो BOID, पासवर्ड वा PIN नदिनुहोस्।"},
        "tools": ["rates"],
    },
    {
        "id": "gold", "file": "items.json", "cat": "nepal",
        # Nepali words are matched anywhere in the text, so plain "सुन" (gold) is left out: it is also the start
        # of "सुनुवाइ" (hearing) and "सुनाए" (told). Use the phrases gold-price stories actually use.
        "words": ["gold", "gold price", "silver price", "tola", "bullion", "fenegosida",
                  "सुनको", "सुन चाँदी", "सुनचाँदी", "चाँदीको", "तोला"],
        # The site's main feeds keep only stories with a finance keyword, and "gold" is not one, so ShareSansar's
        # daily gold-price story never reached items.json (topic had 0 stories 2026-12-14 to 12-20). The topic
        # reads its own news searches instead (headline + link to the publisher, like every other story).
        "feeds": [
            # "when:7d" asks Google News for the last week only; without it the search returns mostly older
            # stories that the age cutoff drops (first live build 2026-12-20: 1 gold story).
            {"name": "Nepal gold price news",
             "url": "https://news.google.com/rss/search?q=gold+price+Nepal+tola+when:7d&hl=en-NP&gl=NP&ceid=NP:en"},
            {"name": "ShareSansar gold price",
             "url": "https://news.google.com/rss/search?q=site:sharesansar.com+gold+when:7d&hl=en-NP&gl=NP&ceid=NP:en"},
            {"name": "सुनको मूल्य समाचार", "lang": "ne",
             "url": "https://news.google.com/rss/search?q=%E0%A4%B8%E0%A5%81%E0%A4%A8%E0%A4%95%E0%A5%8B+%E0%A4%AE%E0%A5%82%E0%A4%B2%E0%A5%8D%E0%A4%AF+when:7d&hl=ne&gl=NP&ceid=NP:ne"},
        ],
        "en": {"name": "Gold and silver prices",
               "title": "Gold price in Nepal today: gold and silver news",
               "desc": "The latest news on gold and silver prices in Nepal (per tola) from Nepali business publishers, collected every hour with links to the full stories.",
               "intro": "News about gold and silver prices in Nepal. The official daily price per tola is set by the "
                        "Federation of Nepal Gold and Silver Dealers' Association (FENEGOSIDA); the stories below "
                        "report it and explain the moves. We do not publish a price of our own. This is news, not "
                        "investment advice."},
        "ne": {"name": "सुन र चाँदीको मूल्य",
               "title": "आज नेपालमा सुनको मूल्य: सुन चाँदी समाचार",
               "desc": "नेपाली व्यावसायिक सञ्चारमाध्यमका नेपालमा सुन र चाँदीको मूल्य (प्रति तोला) सम्बन्धी ताजा समाचार, हरेक घण्टा संकलन।",
               "intro": "नेपालमा सुन र चाँदीको मूल्यसम्बन्धी समाचार। प्रति तोला आधिकारिक दैनिक मूल्य नेपाल सुनचाँदी "
                        "व्यवसायी महासंघले तोक्छ; तलका समाचारले त्यो मूल्य र उतारचढावको कारण बताउँछन्। हामी आफ्नै मूल्य "
                        "प्रकाशित गर्दैनौं। यो समाचार मात्र हो, लगानी सल्लाह होइन।"},
        "tools": ["rates", "week"],
    },
    {
        "id": "bitcoin", "file": "items.json", "cat": "crypto",
        "words": ["bitcoin", "btc", "बिटक्वाइन", "बिटकोइन"],
        "en": {"name": "Bitcoin",
               "title": "Bitcoin news in English and Nepali",
               "desc": "The latest Bitcoin news from crypto and business publishers, collected every hour. News and education only.",
               "intro": "Bitcoin news from crypto and business publishers. Buying, selling and trading crypto is "
                        "illegal in Nepal, and Nepal Rastra Bank has warned people about it. This page is news and "
                        "education only: no trading tips, no price predictions and no exchange links."},
        "ne": {"name": "बिटक्वाइन",
               "title": "बिटक्वाइन समाचार अंग्रेजी र नेपालीमा",
               "desc": "क्रिप्टो र व्यावसायिक सञ्चारमाध्यमका बिटक्वाइनका ताजा समाचार, हरेक घण्टा संकलन। समाचार र जानकारी मात्र।",
               "intro": "क्रिप्टो र व्यावसायिक सञ्चारमाध्यमका बिटक्वाइन समाचार। नेपालमा क्रिप्टो किनबेच र कारोबार गैरकानुनी छ, "
                        "र नेपाल राष्ट्र बैंकले यसबारे सचेत गराएको छ। यो पेज समाचार र जानकारी मात्र हो: कारोबार सुझाव, "
                        "मूल्य अनुमान वा एक्सचेन्ज लिंक छैन।"},
        "tools": [],
    },
    {
        "id": "student-visa", "file": "visa-items.json", "cat": "",
        "words": ["student visa", "student visas", "subclass 500", "international student", "international students",
                  "genuine student", "विद्यार्थी भिसा", "अन्तर्राष्ट्रिय विद्यार्थी"],
        "en": {"name": "Australian student visa",
               "title": "Australia student visa news for Nepali students",
               "desc": "The latest Australian student visa news for Nepali students: rules, caps, fees and work limits, collected every hour.",
               "intro": "News about Australia's student visa (subclass 500) that matters to Nepali students: rule "
                        "changes, enrolment caps, fees, English tests and work limits. This is general information, not "
                        "migration advice. For advice about your own case, use a registered migration agent."},
        "ne": {"name": "अस्ट्रेलिया विद्यार्थी भिसा",
               "title": "नेपाली विद्यार्थीका लागि अस्ट्रेलिया विद्यार्थी भिसा समाचार",
               "desc": "नेपाली विद्यार्थीका लागि अस्ट्रेलियाको विद्यार्थी भिसाका ताजा समाचार: नियम, सीमा, शुल्क र कामको समय।",
               "intro": "नेपाली विद्यार्थीलाई असर गर्ने अस्ट्रेलियाको विद्यार्थी भिसा (सबक्लास ५००) सम्बन्धी समाचार: नियम "
                        "परिवर्तन, भर्ना सीमा, शुल्क, अंग्रेजी परीक्षा र कामको सीमा। यो सामान्य जानकारी हो, माइग्रेसन सल्लाह "
                        "होइन। आफ्नो विषयमा सल्लाहका लागि दर्ता भएको माइग्रेसन एजेन्ट प्रयोग गर्नुहोस्।"},
        "tools": ["visa", "check-agent", "aud-to-npr"],
    },
]

TEXT = {
    "en": {"topics": "Topics", "topics_title": "News topics: NEPSE, NRB, remittance, IPO, gold price, Bitcoin, student visa",
           "topics_desc": "Browse News Nepal by topic: NEPSE, Nepal Rastra Bank, remittance, IPOs, gold and silver prices, Bitcoin and the Australian student visa.",
           "topics_intro": "Pick a topic to see only the stories about it. Each page updates every hour.",
           "stories": "{n} stories", "latest": "Latest stories", "none": "No stories about this topic right now. "
           "We check every hour; see the home page for all the latest news.",
           "sponsor": "Sponsor", "sponsor_h": "Sponsor this topic",
           "sponsor_p": "Put your business beside these stories, clearly marked as a sponsor.",
           "sponsor_link": "Advertise with us",
           "tools": "Useful pages", "more": "More topics", "home": "All headlines",
           "tool": {"rates": "Today's NRB exchange rates", "week": "This week in Nepal money",
                    "aud-to-npr": "AUD to NPR today", "sar-to-npr": "Saudi riyal to NPR", "qar-to-npr": "Qatari riyal to NPR",
                    "aed-to-npr": "UAE dirham to NPR", "myr-to-npr": "Malaysian ringgit to NPR",
                    "krw-to-npr": "Korean won to NPR", "jpy-to-npr": "Japanese yen to NPR",
                    "kwd-to-npr": "Kuwaiti dinar to NPR", "omr-to-npr": "Omani rial to NPR",
                    "bhd-to-npr": "Bahraini dinar to NPR", "gbp-to-npr": "UK pound to NPR",
                    "visa": "Australia visa news", "check-agent": "Check your agent"}},
    "ne": {"topics": "विषयहरू", "topics_title": "समाचार विषय: नेप्से, राष्ट्र बैंक, रेमिट्यान्स, आईपीओ, सुनको मूल्य, बिटक्वाइन, विद्यार्थी भिसा",
           "topics_desc": "विषयअनुसार न्युज नेपाल हेर्नुहोस्: नेप्से, नेपाल राष्ट्र बैंक, रेमिट्यान्स, आईपीओ, सुन चाँदीको मूल्य, बिटक्वाइन र अस्ट्रेलिया विद्यार्थी भिसा।",
           "topics_intro": "विषय छान्नुहोस् र त्यससम्बन्धी समाचार मात्र हेर्नुहोस्। हरेक पेज हरेक घण्टा अपडेट हुन्छ।",
           "stories": "{n} समाचार", "latest": "ताजा समाचार", "none": "अहिले यो विषयमा समाचार छैन। हामी हरेक घण्टा जाँच्छौं; "
           "सबै ताजा समाचारका लागि गृहपृष्ठ हेर्नुहोस्।",
           "sponsor": "प्रायोजक", "sponsor_h": "यो विषय प्रायोजन गर्नुहोस्",
           "sponsor_p": "यी समाचारको छेउमा आफ्नो व्यवसाय राख्नुहोस्, प्रायोजक भनी स्पष्ट लेखिनेछ।",
           "sponsor_link": "हामीसँग विज्ञापन गर्नुहोस्",
           "tools": "उपयोगी पेज", "more": "थप विषय", "home": "सबै समाचार",
           "tool": {"rates": "आजको राष्ट्र बैंक विनिमय दर", "week": "यो हप्ताको नेपाल पैसा",
                    "aud-to-npr": "आज AUD बाट NPR", "sar-to-npr": "साउदी रियाल बाट रुपैयाँ", "qar-to-npr": "कतारी रियाल बाट रुपैयाँ",
                    "aed-to-npr": "युएई दिरहम बाट रुपैयाँ", "myr-to-npr": "मलेसियन रिंगिट बाट रुपैयाँ",
                    "krw-to-npr": "कोरियन वन बाट रुपैयाँ", "jpy-to-npr": "जापानी येन बाट रुपैयाँ",
                    "kwd-to-npr": "कुवेती दिनार बाट रुपैयाँ", "omr-to-npr": "ओमानी रियाल बाट रुपैयाँ",
                    "bhd-to-npr": "बहराइनी दिनार बाट रुपैयाँ", "gbp-to-npr": "बेलायती पाउन्ड बाट रुपैयाँ",
                    "visa": "अस्ट्रेलिया भिसा समाचार", "check-agent": "एजेन्ट जाँच्नुहोस्"}},
}


def topic_page(tid: str) -> str:
    return f"topic-{tid}"


def matcher(words: list[str]) -> re.Pattern:
    """Whole-word match for Latin words (so 'nrb' never matches inside another word); plain match for Nepali."""
    parts = []
    for w in words:
        w = w.strip().lower()
        if not w:
            continue
        parts.append(rf"\b{re.escape(w)}\b" if re.match(r"^[\x00-\x7f]+$", w) else re.escape(w))
    return re.compile("|".join(parts), re.I)


def _text(it: dict) -> str:
    return " ".join(str(it.get(k) or "") for k in ("title", "summary", "title_ne", "summary_ne")).lower()


def match(items: list[dict], topic: dict) -> list[dict]:
    """Stories for a topic, newest first, one copy of each title."""
    rx = matcher(topic["words"])
    seen, out = set(), []
    pool = [i for i in items if i.get("link") and (i.get("title") or "").strip()
            and (not topic.get("cat") or i.get("category") == topic["cat"])]
    for it in sorted(pool, key=lambda i: i.get("published") or "", reverse=True):
        key = it["title"].strip().lower()
        if key in seen or not rx.search(_text(it)):
            continue
        seen.add(key)
        out.append(it)
        if len(out) == MAX_STORIES:
            break
    return out


def topic_feed_items(topic: dict, fetcher, now: datetime | None = None, max_age_days: int = 10) -> list[dict]:
    """Stories from a topic's own news searches (topic["feeds"]): parsed like the main feeds, recent ones only,
    tagged with the topic's category. A feed that fails is reported and skipped, never fatal."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=max_age_days)
    out = []
    for feed in topic.get("feeds") or []:
        f = dict(feed, category=topic.get("cat") or "nepal")
        try:
            got = build.parse_feed(fetcher(f["url"]), f)
        except Exception as e:  # network, HTTP 429, bad XML: keep building
            print(f"  topics: {topic['id']} feed {f['name']!r} failed: {type(e).__name__}: {e}"[:200])
            continue
        fresh = [i for i in got if i.get("published")
                 and cutoff <= datetime.fromisoformat(i["published"]) <= now + timedelta(hours=1)]
        if f.get("lang") == "ne":
            for i in fresh:
                i.setdefault("title_ne", i["title"])
        out.extend(fresh)
    return out


def _load(out: Path, name: str) -> list[dict]:
    try:
        return json.loads((out / name).read_text("utf-8")).get("items", [])
    except (OSError, ValueError, AttributeError):
        return []


def _noindex(page: str) -> str:
    return page.replace('<meta name="theme-color"', '<meta name="robots" content="noindex,follow">\n<meta name="theme-color"', 1)


def _json_ld(cfg: dict, topic: dict, stories: list[dict], lang: str) -> str:
    base = cfg["site"].get("base_url", "").rstrip("/")
    x = topic[lang]
    data = {"@context": "https://schema.org", "@type": "CollectionPage", "name": x["title"],
            "description": x["desc"], "inLanguage": lang,
            "mainEntity": {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": n, "url": s["link"],
                 "name": (s.get("title_ne") if lang == "ne" else "") or s["title"]}
                for n, s in enumerate(stories[:10], 1)]}}
    if base:
        data["url"] = f"{base}/{page_file(topic_page(topic['id']), lang)}"
    # Escape < > & so a headline can never end or confuse the script block.
    js = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return f'<script type="application/ld+json">{js}</script>'



def topic_sponsor(cfg: dict, topic: dict) -> dict | None:
    """The paid sponsor set for this topic, or None. Only an https:// link is used; without one it is plain text."""
    if topic["id"] in NO_SPONSOR:
        return None
    sp = ((cfg.get("monetization") or {}).get("topic_sponsors") or {}).get(topic["id"]) or {}
    text = (sp.get("text") or "").strip()
    if not text:
        return None
    url = (sp.get("url") or "").strip()
    return {"text": text, "text_ne": (sp.get("text_ne") or "").strip(), "url": url if url.startswith("https://") else ""}


def sponsor_card(sp: dict, lang: str) -> str:
    text = esc((sp["text_ne"] if lang == "ne" else "") or sp["text"])
    if sp["url"]:
        text = f'<a href="{esc(sp["url"])}" target="_blank" rel="noopener sponsored">{text}</a>'
    return f'<section class="box sponsor" style="grid-column:1/-1"><h3>{TEXT[lang]["sponsor"]}</h3><p>{text}</p></section>'


def sponsor_invite(lang: str) -> str:
    t = TEXT[lang]
    return (f'<section class="box advertise"><h3>{t["sponsor_h"]}</h3><p>{t["sponsor_p"]}</p>'
            f'<p><a href="{page_file("advertise", lang)}">{t["sponsor_link"]} →</a></p></section>')


def _side(topic: dict | None, lang: str, extra: str = "") -> str:
    t = TEXT[lang]
    parts = []
    tools = (topic or {}).get("tools") or ["rates", "week"]
    if tools:
        lis = "".join(f'<li><a href="{page_file(p, lang)}">{esc(t["tool"][p])}</a></li>' for p in tools)
        parts.append(f'<section class="box"><h3>{t["tools"]}</h3><ul>{lis}</ul></section>')
    others = [o for o in TOPICS if not topic or o["id"] != topic["id"]]
    lis = "".join(f'<li><a href="{page_file(topic_page(o["id"]), lang)}">{esc(o[lang]["name"])}</a></li>' for o in others)
    parts.append(f'<section class="box"><h3>{t["more"]}</h3><ul>{lis}</ul></section>')
    return f'<aside class="side">{"".join(parts)}{extra}</aside>'


def render(cfg: dict, topic: dict, stories: list[dict], lang: str) -> str:
    t, x, s = TEXT[lang], topic[lang], cfg["site"]
    cats = {c["id"]: build.tr(c.get("label_i18n") or {"en": c["label"]}, lang) for c in cfg["categories"]}
    cats.setdefault("visa", build.T[lang]["visa"])
    colors = build.cat_colors(cfg)
    cards = [build.story_card(it, lang, cats, colors=colors) for it in stories]
    sponsor = topic_sponsor(cfg, topic)
    if sponsor:
        cards.insert(SPONSOR_AFTER, sponsor_card(sponsor, lang))   # goes last when there are fewer stories
    if not stories:
        cards.insert(0, f'<p class="empty">{t["none"]}</p>')
    cards = "\n".join(cards)
    invite = sponsor_invite(lang) if not sponsor and topic["id"] not in NO_SPONSOR and len(stories) >= MIN_STORIES else ""
    body = f"""<main id="main" class="wrap layout">
  <div class="feed">
    <p class="crumbs"><a href="{page_file('index', lang)}">{t['home']}</a> · <a href="{page_file('topics', lang)}">{t['topics']}</a></p>
    <div class="intro">
      <h1>{esc(x['name'])}</h1>
      <p>{esc(x['intro'])}</p>
      <p class="updated">{t['stories'].format(n=len(stories))}</p>
    </div>
    <h2>{t['latest']}</h2>
    <div class="stories">
{cards}
    </div>
  </div>
  {_side(topic, lang, invite)}
</main>
{_json_ld(cfg, topic, stories, lang)}"""
    kind = "visa" if topic["file"] == "visa-items.json" else "crypto"
    page = page_shell(cfg, lang, topic_page(topic["id"]), f"{x['title']} | {s['title']}", body,
                      description=x["desc"], kind=kind, nav_as="index")
    return page if len(stories) >= MIN_STORIES else _noindex(page)


def render_index(cfg: dict, counts: dict[str, int], lang: str) -> str:
    t, s = TEXT[lang], cfg["site"]
    lis = "".join(
        f'<li style="margin:0 0 14px"><a href="{page_file(topic_page(o["id"]), lang)}"><b>{esc(o[lang]["name"])}</b></a> '
        f'<span class="muted small">{t["stories"].format(n=counts.get(o["id"], 0))}</span><br>'
        f'<span class="muted">{esc(o[lang]["desc"])}</span></li>' for o in TOPICS)
    body = (f'<main id="main" class="wrap layout"><div class="feed"><div class="intro"><h1>{t["topics"]}</h1>'
            f'<p>{t["topics_intro"]}</p></div><ul class="topic-list" style="list-style:none;padding:0">{lis}</ul></div>{_side(None, lang)}</main>')
    return page_shell(cfg, lang, "topics", f"{t['topics_title']} | {s['title']}", body,
                      description=t["topics_desc"], nav_as="index")


def live_tools(out: Path, tools: list[str], lang: str) -> list[str]:
    """The topic's tool links, without optional pages this build did not make."""
    return [p for p in tools if p not in OPTIONAL_TOOLS or (out / page_file(p, lang)).exists()]


def add_to_sitemap(out: Path, base: str, pages: list[str]) -> int:
    sm = out / "sitemap.xml"
    if not base or not sm.exists():
        return 0
    text = sm.read_text("utf-8")
    if "</urlset>" not in text:
        return 0
    new = [p for p in pages if f"/{p}</loc>" not in text]
    urls = "".join(f"<url><loc>{esc(base.rstrip('/') + '/' + p)}</loc></url>" for p in new)
    sm.write_text(text.replace("</urlset>", urls + "</urlset>"), "utf-8")
    return len(new)


def make(out: Path, cfg: dict, fetcher=None, now: datetime | None = None) -> dict:
    """fetcher(url) -> bytes reads a topic's own feeds; None (tests) skips them."""
    files = {f: _load(out, f) for f in {t["file"] for t in TOPICS}}
    counts, indexed, pages = {}, [], []
    max_age = int(cfg["site"].get("max_age_days", 10))
    for topic in TOPICS:
        extra = topic_feed_items(topic, fetcher, now, max_age) if fetcher and topic.get("feeds") else []
        stories = match(files[topic["file"]] + extra, topic)
        counts[topic["id"]] = len(stories)
        for lang in build.LANGS:
            name = page_file(topic_page(topic["id"]), lang)
            (out / name).write_text(render(cfg, dict(topic, tools=live_tools(out, topic["tools"], lang)), stories, lang), "utf-8")
            pages.append(name)
            if len(stories) >= MIN_STORIES:
                indexed.append(name)
    for lang in build.LANGS:
        name = page_file("topics", lang)
        (out / name).write_text(render_index(cfg, counts, lang), "utf-8")
        pages.append(name)
        indexed.append(name)
    added = add_to_sitemap(out, cfg["site"].get("base_url", ""), indexed)
    print("  topics: " + ", ".join(f"{k} {v}" for k, v in counts.items())
          + f"; {len(pages)} pages, {added} sitemap entries added")
    return {"counts": counts, "pages": pages, "indexed": indexed}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--out", default=str(ROOT / "public"))
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text("utf-8"))
    if os.environ.get("SITE_BASE_URL"):
        cfg["site"]["base_url"] = os.environ["SITE_BASE_URL"]
    make(Path(args.out), cfg, fetcher=build.fetch)


if __name__ == "__main__":
    main()
