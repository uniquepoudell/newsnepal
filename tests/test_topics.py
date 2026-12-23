"""Offline test for the topic pages. Run: python tests/test_topics.py"""
import json, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import topics  # noqa: E402

cfg = json.loads((HERE.parent / "config.json").read_text("utf-8"))
cfg["site"]["base_url"] = "https://example.org/news"


def it(title, cat="nepal", src="ShareSansar", when="2026-11-30T08:00:00+00:00", n=[0], **kw):
    n[0] += 1
    return dict({"title": title, "link": f"https://pub.example/{n[0]}", "source": src, "category": cat,
                 "published": when, "summary": ""}, **kw)


ITEMS = [
    it("NEPSE gains 20 points as banks rally", when="2026-11-30T09:00:00+00:00"),
    it("NEPSE gains 20 points as banks rally", src="Other"),          # same title: kept once
    it("Share market closes flat", when="2026-11-29T09:00:00+00:00"),
    it("सेयर बजारमा सुधार", when="2026-11-28T09:00:00+00:00"),         # Nepali words match
    it("Stock market in New York hits record", cat="global"),          # wrong category for NEPSE
    it("Nepal Rastra Bank keeps policy rate", summary="The monetary policy review..."),
    it("SNRBX index story", summary="unrelated"),                     # 'nrb' only inside a word: no match
    it("Remittance inflow up 12 percent"),
    it("Bitcoin climbs <script>alert(1)</script>", cat="crypto", src="CoinDesk"),
    it("Bitcoin ETF flows", cat="crypto", src="CoinDesk"),
    it("Bitcoin miners in Texas", cat="global"),                       # Bitcoin page is crypto only
    it("Hydropower IPO opens Sunday", title_ne="जलविद्युत् आईपीओ आइतबारदेखि"),
    it("bad item without link", link=""),
    it("Gold price rises by Rs 1,200 per tola", when="2026-11-30T07:00:00+00:00"),
    it("सुनको मूल्य घट्यो", when="2026-11-29T07:00:00+00:00"),            # Nepali gold phrase
    it("अदालतमा सुनुवाइ सकियो"),                                         # 'hearing' starts with सुन: no match
    it("Goldman Sachs raises forecast"),                                  # whole word only
    it("Gold hits record in London", cat="global"),                       # gold page is Nepal only
]
VISA = [it("Student visa fees rise again", cat="visa", src="SBS Nepali"),
        it("New cap on international students", cat="visa"),
        it("Partner visa processing times", cat="visa")]

# Whole-word matching for Latin words.
rx = topics.matcher(["nrb", "ipo"])
assert rx.search("the nrb said") and rx.search("nrb's rule") and not rx.search("snrbx") and not rx.search("tipoff")

with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    (out / "items.json").write_text(json.dumps({"items": ITEMS}))
    (out / "visa-items.json").write_text(json.dumps({"items": VISA}))
    (out / "sitemap.xml").write_text('<?xml version="1.0"?>\n<urlset><url><loc>https://example.org/news/index.html</loc></url></urlset>\n')
    res = topics.make(out, cfg)
    c = res["counts"]
    assert c["nepse"] == 3, c            # deduped, Nepali match, no global story
    assert c["nrb"] == 1, c              # whole word only
    assert c["remittance"] == 1, c
    assert c["bitcoin"] == 2, c          # crypto category only
    assert c["ipo"] == 1, c
    assert c["student-visa"] == 2, c     # reads visa-items.json
    assert c["gold"] == 2, c             # Nepal only, whole word, no false Nepali match

    for t in topics.TOPICS:
        for name in (f"topic-{t['id']}.html", f"topic-{t['id']}.ne.html"):
            assert (out / name).exists(), name
    assert (out / "topics.html").exists() and (out / "topics.ne.html").exists()

    nepse = (out / "topic-nepse.html").read_text("utf-8")
    assert "<title>NEPSE news today" in nepse
    assert 'rel="canonical" href="https://example.org/news/topic-nepse.html"' in nepse
    assert "noindex" not in nepse
    assert nepse.index("NEPSE gains 20 points") < nepse.index("Share market closes flat")   # newest first
    assert nepse.count("NEPSE gains 20 points as banks rally</a></h2>") == 1
    assert "New York" not in nepse
    assert '"@type": "CollectionPage"' in nepse and '"@type": "ListItem"' in nepse
    ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', nepse, re.S).group(1)
    assert json.loads(ld)["url"] == "https://example.org/news/topic-nepse.html"
    assert 'href="rates.html"' in nepse and 'href="topic-nrb.html"' in nepse

    # Thin pages exist (links never break) but are noindex and out of the sitemap.
    nrb = (out / "topic-nrb.html").read_text("utf-8")
    assert '<meta name="robots" content="noindex,follow">' in nrb
    sm = (out / "sitemap.xml").read_text("utf-8")
    assert "/topic-nepse.html</loc>" in sm and "/topic-nepse.ne.html</loc>" in sm and "/topics.html</loc>" in sm
    assert "/topic-nrb.html</loc>" not in sm and "/topic-student-visa.html</loc>" not in sm
    assert sm.count("/index.html</loc>") == 1

    # Headlines are escaped in the page and in JSON-LD.
    btc = (out / "topic-bitcoin.html").read_text("utf-8")
    assert "<script>alert" not in btc and "Texas" not in btc
    assert "illegal in Nepal" in btc and "CoinDesk" in btc and "no exchange links" in btc
    ne = (out / "topic-ipo.ne.html").read_text("utf-8")
    assert 'lang="ne"' in ne and "जलविद्युत् आईपीओ आइतबारदेखि" in ne and "BOID" in ne

    visa = (out / "topic-student-visa.html").read_text("utf-8")
    assert "Student visa fees rise again" in visa and "Partner visa" not in visa
    assert "not migration advice" in visa and 'href="check-agent.html"' in visa

    idx = (out / "topics.html").read_text("utf-8")
    assert all(f'href="topic-{t["id"]}.html"' in idx for t in topics.TOPICS)

    # Running twice never duplicates sitemap entries.
    topics.make(out, cfg)
    assert (out / "sitemap.xml").read_text("utf-8").count("/topic-nepse.html</loc>") == 1
print("OK: topic pages")

# No saved stories at all: every page still builds, all noindex, no crash.
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    res = topics.make(out, cfg)
    assert all(v == 0 for v in res["counts"].values())
    assert "noindex" in (out / "topic-nepse.html").read_text("utf-8")
    assert "No stories about this topic" in (out / "topic-nepse.html").read_text("utf-8")
print("OK: topic page fallbacks")

# Topics with their own news searches (gold): stories come in through a fetcher, old ones and other topics'
# stories are dropped, Nepali feed titles count as Nepali, a failing feed never stops the build.
from datetime import datetime, timedelta, timezone  # noqa: E402
NOW = datetime(2026, 12, 20, 6, 0, tzinfo=timezone.utc)


def rss(*rows):
    items = "".join(f"<item><title>{t} - {src}</title><link>https://news.google.com/articles/{n}</link>"
                    f"<pubDate>{(NOW - timedelta(days=age)).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>"
                    f"<source url=\"https://{src.lower()}.example\">{src}</source></item>"
                    for n, (t, src, age) in enumerate(rows))
    return f"<?xml version=\"1.0\"?><rss><channel>{items}</channel></rss>".encode()


calls = []


def fake_fetch(url):
    calls.append(url)
    if "hl=ne" in url:
        return rss(("सुनको मूल्य तोलामा ५०० ले बढ्यो", "Onlinekhabar", 1))
    return rss(("Gold Price Falls by Rs. 7300 in Tola; Silver by 200", "ShareSansar", 0),
               ("Gold and Silver Price Rises; Check Today's Updated Rate", "ShareSansar", 2),
               ("Gold price hits record per tola", "Nepalnews", 30),        # older than max_age_days: dropped
               ("Hydropower company opens IPO", "ShareSansar", 0))          # no gold word: dropped


assert topics.topic_feed_items({"id": "x", "cat": "nepal"}, fake_fetch) == []   # topic without feeds
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    (out / "sitemap.xml").write_text('<?xml version="1.0"?><urlset></urlset>', "utf-8")
    (out / "items.json").write_text(json.dumps({"items": []}), "utf-8")
    res = topics.make(out, cfg, fetcher=fake_fetch, now=NOW)
    assert res["counts"]["gold"] == 3, res["counts"]
    assert len(calls) == 3 and all("news.google.com" in u for u in calls), calls   # only the gold topic fetches
    assert all("when:7d" in u for u in calls), calls                               # last week only
    assert res["counts"]["gold"] == 3                                              # same story twice: kept once
    assert res["counts"]["nepse"] == 0 and res["counts"]["ipo"] == 0              # feed stories stay in gold
    gold = (out / "topic-gold.html").read_text("utf-8")
    assert "Gold Price Falls by Rs. 7300 in Tola" in gold and "record per tola" not in gold
    assert "ShareSansar" in gold and " - ShareSansar<" not in gold                  # publisher credited, not doubled
    assert "noindex" not in gold and "/topic-gold.html</loc>" in (out / "sitemap.xml").read_text("utf-8")
    assert "सुनको मूल्य तोलामा" in (out / "topic-gold.ne.html").read_text("utf-8")

    def broken(url):
        raise OSError("HTTP Error 429: Too Many Requests")
    res = topics.make(out, cfg, fetcher=broken, now=NOW)
    assert res["counts"]["gold"] == 0 and "noindex" in (out / "topic-gold.html").read_text("utf-8")
print("OK: topic feeds (gold)")

# Sponsor spot: an invitation while nothing is sold, one labelled card once it is, never on Bitcoin.
import copy  # noqa: E402
cfg["monetization"].pop("topic_sponsors", None)
many = [it(f"NEPSE story number {n}", when=f"2026-11-{30 - n:02d}T09:00:00+00:00") for n in range(5)] \
    + [it(f"Bitcoin story {n}", cat="crypto") for n in range(4)] + [it("Remittance inflow rises")]
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    (out / "items.json").write_text(json.dumps({"items": many}), "utf-8")

    def read(name):
        return (out / name).read_text("utf-8")

    topics.make(out, cfg)
    assert read("topic-nepse.html").count("Sponsor this topic") == 1
    assert 'href="advertise.html"' in read("topic-nepse.html") and 'href="advertise.ne.html"' in read("topic-nepse.ne.html")
    assert 'class="box sponsor"' not in read("topic-nepse.html")
    for name in ("topic-bitcoin.html", "topic-remittance.html", "topics.html"):   # crypto, thin page, topic list
        assert "Sponsor this topic" not in read(name), name

    c2 = copy.deepcopy(cfg)
    c2["monetization"]["topic_sponsors"] = {
        "nepse": {"text": "Acme <b>Books</b>", "text_ne": "एक्मे पुस्तक", "url": "https://acme.example/?a=1&b=2"},
        "remittance": {"text": "Plain Co", "url": "javascript:alert(1)"},
        "bitcoin": {"text": "Some Exchange", "url": "https://exchange.example"}}
    topics.make(out, c2)
    page = read("topic-nepse.html")
    assert page.count('class="box sponsor"') == 1 and "<h3>Sponsor</h3>" in page and "Sponsor this topic" not in page
    assert '<a href="https://acme.example/?a=1&amp;b=2" target="_blank" rel="noopener sponsored">Acme &lt;b&gt;Books&lt;/b&gt;</a>' in page
    feed = page.split('<div class="stories">')[1]
    assert feed.split('class="box sponsor"')[0].count("<article") == 4 and feed.count("<article") == 5
    assert "acme.example" not in page.split("application/ld+json")[1], "a sponsor is never listed as a story"
    assert "<h3>प्रायोजक</h3>" in read("topic-nepse.ne.html") and "एक्मे पुस्तक" in read("topic-nepse.ne.html")
    assert "Plain Co" in read("topic-remittance.html") and "javascript:" not in read("topic-remittance.html")
    assert "Some Exchange" not in read("topic-bitcoin.html") and "exchange.example" not in read("topic-bitcoin.html")
print("OK: topic sponsor spot")
