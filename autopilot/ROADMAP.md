# Roadmap (ranked, top = next)

Rank by: more readers or more income per hour of work. Keep each item small enough for one run, or split it.

## Next
0a. **Fast-money pivot (owner, 2026-11-26: "find something which can earn asap").** The site gets almost no
    visitors, and a news aggregator ranks poorly in Google because the stories are on other sites too. Build
    daily *utility* pages that people search every day and that we can fill from official or open data:
    - ~~"AUD to NPR today" and "NRB exchange rate today" pages~~ Done 2026-11-26 (PR #12, `rates.html`).
    - ~~Daily dated rate pages~~ Done 2026-11-26 (PR #15): `rates-YYYY-MM-DD.html`, `rates-archive.html`, change
      arrows on `rates.html`. History = last 31 NRB days per build merged with live `rates-history.json`.
    - ~~Per-currency landing pages~~ Done 2026-11-27 (PR #18): `aud-`, `sar-`, `qar-`, `aed-`, `myr-`, `krw-`,
      `usd-to-npr.html` (+ Nepali), amounts table, last 14 NRB days. GorkhaPay link only on AUD (it compares AUD only).
    - **Next:** a Nepali-first headline on the corridor pages (e.g. "साउदी रियाल आजको दर") and more currencies once
      Search Console shows which pages get searches (needs own domain).
    - Built 2026-12-22, live once its PR is merged: `jpy-`, `kwd-`, `omr-`, `bhd-`, `gbp-to-npr` (+ Nepali) in
      `scripts/corridors.py` (own workflow step before topics, NRB rates only), linked from the rates page, the
      seven older currency pages and the remittance topic.
    - "Gold and silver price today in Nepal" (only from the official FENEGOSIDA published rate; skip if no
      reliable source can be read automatically).
    - "IPO calendar Nepal": open and upcoming IPOs from the NEPSE / SEBON news we already collect, with links to
      the official result checker (never ask readers for their BOID or login).
0b. ~~**Daily share card.**~~ Done 2026-11-29 (PR link in log): `share/today.png` (1080x1080, NRB buying rates for
    AUD, USD, SAR, QAR, AED, MYR, KRW + 3 headlines), `share/today.txt`, `share/today.ne.txt`, `share/index.html`
    (noindex). No NEPSE line yet: no official NEPSE number source wired in. Built by `scripts/share_card.py` as a
    separate workflow step, so it never touches `build.py`.
    **Next:** link `/share/` from the About page once PR #20 (citizenship page, touches `build.py`) merges. Since
    2026-12-05 `share/today.png` is also every page's `og:image` (see 2).
0d. ~~**"This week in Nepal money" weekly page**~~ Done 2026-11-30 (PR #23): `week.html` (+ Nepali, last 7 days),
    `week-YYYY-MM-DD.html` per past Nepal week (Sun to Sat), weekend captions `share/week.txt` / `week.ne.txt`, in the
    sitemap. Built by `scripts/weekly.py` as its own workflow step. 2026-12-05: linked from every page's footer
    ("Explore" line, `scripts/sitelinks.py`). **Next:** a nav link once PR #20 merges.
0c. ~~**Sell what we already have.**~~ Done 2026-11-28 (PR #19): "Our checklists" box (A$5 each, links to the
    GorkhaPay sales pages) in the visa sidebar on all 8 visa pages and on `aud-to-npr.html`. Next step: a short
    in-story line under visa stories once topic/story pages exist (ROADMAP 1).
1. **Story and topic pages for search traffic.** Topic pages done 2026-12-01 (PR #24, `scripts/topics.py`, own
   workflow step): `topic-nepse`, `topic-nrb`, `topic-remittance`, `topic-ipo`, `topic-bitcoin`,
   `topic-student-visa` (+ `.ne.html`) and `topics.html`, each with its own title, description, intro, stories,
   CollectionPage JSON-LD; pages with fewer than 3 stories are `noindex` and left out of the sitemap.
   **Next:** add "Topics" to the main nav and topic links under the home page chips once PR #20 frees `build.py`;
   read the build log line `topics:` to see which topics are thin and tune their words; then single story pages.
2. **SEO basics on every page.** 2026-12-05 (`scripts/sitelinks.py`, own workflow step before PWA): every page
   now gets `og:site_name`, `og:locale`, `og:url`, `og:image` (the daily share card, 1080x1080) and a Twitter
   `summary` card, plus a footer "Explore" line to week, topics, digest and rates archive (pages that only the
   sitemap reached before). Canonical + hreflang were already there. 2026-12-17: home pages (EN/NE) get
   schema.org `WebSite` + `Organization` JSON-LD (name, address, language, logo) from `sitelinks.py`; no
   SearchAction because search is in-page only. **Next:** a per-page picture (topic or story image) instead of the
   share card, better titles; most need `build.py`, so wait for PR #20.
2b. ~~**"Nepal money today" hub page**~~ Done 2026-12-15 (`scripts/hub.py`, own workflow step after digest, before
    sitelinks): `money.html` + `money.ne.html`, NRB buying rates for the 7 corridor currencies (each linking to its
    corridor page), links to rates, past rates, digest, week, the money topics (NEPSE, NRB, remittance, IPO, gold),
    the GorkhaPay comparison and our checklists; in the sitemap and first in every footer "Explore" line.
    2026-12-16: a "Nepal money today" box now sits first in the home page sidebar (EN/NE, added by `hub.py`): the 7
    NRB buying rates linking to their corridor pages, plus links to `money.html` and the digest. This also covers
    "link the digest from the home page" (3) and the rates part of "Today in 60 seconds" on the home page (5).
    **Next:** put the hub in the main nav once PR #20 frees `build.py`.
2c. ~~**Gold price news topic**~~ Done 2026-12-14: `topic-gold` (+ `.ne`) in `scripts/topics.py`, Nepal stories only,
    whole-word English match and Nepali phrases (`सुनको`, `सुनचाँदी`, `तोला`; plain `सुन` left out because it also starts
    `सुनुवाइ`). No price number of our own. 2026-12-14 to 12-20 builds: `gold 0` (page noindex until 3 stories).
    2026-12-20: cause found: the main feeds keep only stories with a finance keyword and "gold" is not one, so
    ShareSansar's daily gold-price story was dropped before topics ran (`config.json` is held by PR #20). Fix:
    topics can now read their own news searches (`feeds` in `scripts/topics.py`); gold reads Google News
    "gold price Nepal tola" (EN) and "सुनको मूल्य" (NE); first live build gave 1 story, so the same day the searches
    got `when:7d` (last week only) plus a ShareSansar gold search. **Next:** check the build log `topics: ... gold N`;
    if NE stays thin, try another Nepali phrase. Add "gold" to the main keywords once PR #20 frees `config.json`.
3. ~~**Daily email digest, ready to switch on.**~~ Done 2026-12-03 (PR #26, `scripts/digest.py`, own workflow step
   before PWA): `digest.html` + `digest.ne.html` "Today in Nepal money" (NRB buying rates for the 7 corridor
   currencies, top 8 Nepal + 3 crypto stories of the last 24 hours, max 2 per publisher) and `digest.xml`, an
   RSS-to-email feed with one item per Nepal day from 06:00 NPT, 14 days kept. Signup button hidden until the owner
   sets the repo variable `NEWSLETTER_SIGNUP_URL`. Footer link done 2026-12-05. "Forward this to a friend" line in
   each email done 2026-12-19 (points forwarded readers to the signup link once set, else to `digest.html`).
   **Next:** once PR #20 merges, link the digest from the home page; sponsor line in the email
   once there are subscribers.
4. **Speed.** Lazy-load images below the fold, set width and height on images, inline the critical CSS, and
   keep each page small. Record before and after page sizes in `log.md`.
5. **"Most read" and "Today in 60 seconds".** (2026-12-03: the 60-second digest page now exists, see 3; left: a block
   on the home page, needs `build.py`.) A short daily summary block at the top (headline list, rates,
   NEPSE move) that is easy to share on Facebook and Viber, with a share-image card.
6. ~~**PWA.**~~ Done 2026-12-02 (PR #25, `scripts/pwa.py`, last workflow step): `manifest.webmanifest` (icons
   192/512/maskable from our own logo mark, shortcuts to Rates, AUD to NPR, Visa), network-first `sw.js` that saves
   up to 80 pages/pictures for offline reading, bilingual `offline.html`, links added to every page. **Next:** a
   small "Add News Nepal to your home screen" line on the rates and corridor pages once `build.py` is free.
7. **NEPSE and rates widgets.** A daily NEPSE index line and NRB rate table page (from official sources only),
   good for search ("NRB exchange rate today", "NEPSE today").
8. **Sponsor slot.** "Advertise with us" page done 2026-12-21 (`scripts/advertise.py`, own workflow step before
   sitelinks): `advertise.html` + `.ne`, the sponsor spots that exist (home sidebar, visa sidebar, MARN-checked
   agent listing, digest line once the list opens), labelling rules, who we turn down, no numbers or prices;
   contact = repo variable `ADVERTISE_CONTACT_URL`, else `contact_email`, else a pre-filled public GitHub issue.
   A "Sponsor this spot" box sits last in the home sidebar while no sponsor is set; footer Explore link.
   Built 2026-12-23, live once its PR is merged: one sponsor per topic page (`monetization.topic_sponsors` in
   `config.json`, see GUIDE.md), a labelled row after the fourth story; until one is sold, a "Sponsor this topic"
   box in the sidebar. Never on Bitcoin, never on thin pages.
   **Next:** a sponsor line in the digest email (`digest.py`) once there are subscribers; the home-page placeholder text in `build.py` once PR #20 merges.
9. **Better Nepali.** Once the owner adds `ANTHROPIC_API_KEY`, check translations and the Nepali pages' titles.
10. **Feed quality.** Drop off-topic stories, add good feeds (official NRB, SEBON, Home Affairs), dedupe better.
    2026-11-26 build: SBS Nepali keeps 1 of 69 and "Nepali news: Australia visa" 0 of 3; check their keyword match.

## Done
- 2026-12-21: "Advertise with News Nepal" page (EN/NE) + "Sponsor this spot" home sidebar box.
- 2026-12-20: Gold topic reads its own gold-price news searches (was empty for a week).
- 2026-12-19: "Forward this to a friend" line in every digest email (Morning Brew idea).
- 2026-12-19: Home page "Nepal money today" sidebar box (PR #33) and WebSite + Organization JSON-LD on the home
  pages (PR #34), merged after 3 days waiting; build+deploy green (run 50483766771, home box on 2 pages).
- 2026-12-17: WebSite + Organization structured data on the home pages (EN/NE), for site name and logo in Google.
- 2026-12-16: "Nepal money today" box on the home page sidebar (NRB rates, hub and digest links).
- 2026-12-15: "Nepal money today" hub page (EN/NE) linking every money page, first in the footer Explore line.
- 2026-12-14: Gold and silver price topic page (EN/NE). Build green again after PR #27 merged (red 2026-12-06 to 12-14).
- 2026-12-03: Daily email digest page + RSS-to-email feed, signup switch (PR #26).
- 2026-12-02: Add to home screen + offline reading (PWA) on every page (PR #25).
- 2026-12-01: Topic pages for search (NEPSE, NRB, remittance, IPO, Bitcoin, student visa) + topics index (PR #24).
- 2026-11-30: Weekly "This week in Nepal money" pages and weekend captions (PR #23).
- 2026-11-29: Daily share card at `/share/` (picture + English and Nepali captions).
- 2026-11-28: "Our checklists" product box on visa pages and AUD to NPR (PR #19).
- 2026-11-27: Currency landing pages (`sar-to-npr.html` etc., PR #18).
- 2026-11-27: NRB API retries + last saved NRB day before market fallback (PR #17). Builds 2026-11-26 11:54 to
  2026-11-27 02:55 UTC had shown market rates because NRB dropped requests.
- 2026-11-26: Dated daily NRB rate pages + archive + day-on-day change arrows (PR #15).
- 2026-11-26: Rates page: AUD to NPR today, full NRB table (22 currencies), converter, GorkhaPay link (PR #12).
- 2026-11-26: redesign, logo, topic chips, search, dark mode, share, ticker, support page with Stripe link.
- 2026-11-26: AI illustrations for stories without a publisher picture (v2 prompt, web-sized).
