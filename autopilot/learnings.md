# Learnings (newest at the top)

- 2026-11-30: A post-build script can import `build.py` and call `page_shell` to get the full site header, nav and footer without editing `build.py`, so new page types can ship while another PR holds `build.py`. Sitemap entries can be appended to the built `sitemap.xml`.
- 2026-11-29: When another open PR is changing `build.py`, ship features as separate scripts run as their own workflow step on the built `public/` folder (share card). Tests run before `pip install pillow`, so Pillow-dependent tests must pass without it too. NRB still drops the first 1-2 tries (DNS failure this time) but retries recovered 31 days.
- 2026-11-27: NRB's forex API often drops or stalls a request from GitHub Actions (3 builds in a row on 2026-11-26/27), then works on the next try. Retry and keep the last saved NRB day rather than switching to market rates. Cloudflare Workers AI free tier (10,000 neurons/day) runs out within the day at hourly builds.
- 2026-11-26: Pages in a subfolder (`rates/2026-11-26.html`) would break the site's relative CSS/JS/nav links; use flat names (`rates-2026-11-26.html`). Branch names `autopilot/news-<date>` can clash with a same-day run: add a suffix.
- 2026-11-26: Google results for "AUD to NPR today" are all big converters (Wise, XE, Instarem, Paytm), many with one URL per amount (`?amount=10`). We won't outrank them in English; our edge is the official NRB rate, Nepali-language pages and Gulf/Malaysia corridors. Prefer Nepali titles and dated daily pages.

