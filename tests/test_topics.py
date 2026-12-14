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
