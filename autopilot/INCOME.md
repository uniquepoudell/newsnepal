# Income plan

The honest starting point: the site is new, so traffic is near zero and it earns nothing yet. Income comes from
**readers first**, then from turning readers into money. Every item below says what Claude can do alone and what
only the owner can do (signups and payouts must be in the owner's name).

| # | Income source | Status | Claude does | Owner does |
|---|---|---|---|---|
| 1 | Direct support (Stripe) | Live on Support button since 2026-11-26 | Places the button well, thanks page | Nothing |
| 2 | Email digest + sponsors in it | Planned (ROADMAP 3) | Builds digest and signup box | Picks provider and signs up (free) |
| 3 | Remittance affiliate links (Remitly, Wise) via GorkhaPay | GorkhaPay applying; News Nepal `rates.html` sends senders to the GorkhaPay comparison since 2026-11-26 | Adds links where money transfer fits | Signs up to the partner programs |
| 4 | Display ads (Google AdSense) | Waiting on own domain | `adsense` id already supported in config | Gets the domain, applies to AdSense |
| 5 | Sponsored cards and "Advertise" page | Planned (ROADMAP 8) | Builds slot and page | Agrees deals, sends Stripe invoices |
| 6 | Paid checklists (GorkhaPay products) | On sale at GorkhaPay; linked from News Nepal visa pages and AUD to NPR page since 2026-11-28 (PR #19) | Keeps links and price in step with GorkhaPay `config.json` | Nothing |
| 7 | Crypto donations | Live | Keeps the box tidy | Nothing |
| 8 | Social reach via daily share card (brings readers to the rates and checklist pages) | Ready since 2026-11-29 at `/share/` | Builds the picture and captions every hour; weekend captions (`share/week.txt`) since 2026-11-30 | Posts it by hand to own Facebook page / Viber groups (optional, 30 seconds a day) |

Rejected: crypto exchange or trading referrals (illegal in Nepal), paid visa advice (needs MARA registration),
selling readers' data, spammy popups.

## Waiting on owner (in order of value)
1. Buy and point a normal domain (.com or .com.np) at the site: see `DOMAIN.md`. Needed for AdSense and SEO.
2. Pick an email provider and add its signup form id when ROADMAP 3 ships.
3. Sign up to Remitly and Wise partner programs (also helps GorkhaPay).
4. Optional: `ANTHROPIC_API_KEY` repo secret for Nepali translations.
5. Optional, free: post the daily share card from https://uniquepoudell.github.io/newsnepal/share/ to your own
   Facebook page or Viber groups. It is the fastest way to get first readers while the site has no search traffic.
