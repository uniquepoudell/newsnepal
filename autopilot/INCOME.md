# Income plan

The honest starting point: the site is new, so traffic is near zero and it earns nothing yet. Income comes from
**readers first**, then from turning readers into money. Every item below says what Claude can do alone and what
only the owner can do (signups and payouts must be in the owner's name).

| # | Income source | Status | Claude does | Owner does |
|---|---|---|---|---|
| 1 | Direct support (Stripe) | Live on Support button since 2026-11-26 | Places the button well, thanks page | Nothing |
| 2 | Email digest + sponsors in it | Ready to switch on since 2026-12-03 (PR #26): `digest.html` and RSS-to-email feed `digest.xml` | Builds the digest every hour, shows the signup button once the variable is set | Picks provider, signs up (free), connects the feed, sets `NEWSLETTER_SIGNUP_URL` |
| 3 | Remittance affiliate links (Remitly, Wise) via GorkhaPay | GorkhaPay applying; News Nepal `rates.html` sends senders to the GorkhaPay comparison since 2026-11-26 | Adds links where money transfer fits | Signs up to the partner programs |
| 4 | Display ads (Google AdSense) | Waiting on own domain | `adsense` id already supported in config | Gets the domain, applies to AdSense |
| 5 | Sponsored cards and "Advertise" page | `advertise.html` (+ Nepali) live since 2026-12-21, linked from the home sidebar and every footer; enquiries open a public GitHub issue until a contact is set (ROADMAP 8). Topic page sponsor spots built 2026-12-23, waiting on merge | Builds the page and slots, keeps the turn-down list | Answers enquiries, agrees deals, sends Stripe invoices; optional: sets `ADVERTISE_CONTACT_URL` |
| 6 | Paid checklists (GorkhaPay products) | On sale at GorkhaPay; linked from News Nepal visa pages and AUD to NPR page since 2026-11-28 (PR #19) | Keeps links and price in step with GorkhaPay `config.json` | Nothing |
| 7 | Crypto donations | Live | Keeps the box tidy | Nothing |
| 8 | Social reach via daily share card (brings readers to the rates and checklist pages) | Ready since 2026-11-29 at `/share/` | Builds the picture and captions every hour; weekend captions (`share/week.txt`) since 2026-11-30 | Posts it by hand to own Facebook page / Viber groups (optional, 30 seconds a day) |

Rejected: crypto exchange or trading referrals (illegal in Nepal), paid visa advice (needs MARA registration),
selling readers' data, spammy popups.

## Waiting on owner (in order of value)
0. Two minutes, unblocks daily publishing: at https://github.com/settings/emails turn on "Keep my email addresses
   private". Until then every merged PR shows your personal email in the public history.
1. Buy and point a normal domain (.com or .com.np) at the site: see `DOMAIN.md`. Needed for AdSense and SEO.
2. Switch on the email digest (free, about 10 minutes, after PR #26 is merged): sign up to Buttondown, MailerLite or
   Beehiiv (all have a free tier with RSS-to-email); create an RSS-to-email automation from
   `https://uniquepoudell.github.io/newsnepal/digest.xml` (send daily, one email per new item); then in GitHub go to
   Settings > Secrets and variables > Actions > Variables and add `NEWSLETTER_SIGNUP_URL` = your public signup
   page link (must start with https://). The signup button appears on `digest.html` at the next hourly build.
3. Sign up to Remitly and Wise partner programs (also helps GorkhaPay).
4. Optional: `ANTHROPIC_API_KEY` repo secret for Nepali translations.
5. Optional, free: post the daily share card from https://uniquepoudell.github.io/newsnepal/share/ to your own
   Facebook page or Viber groups. It is the fastest way to get first readers while the site has no search traffic.
6. Optional, free: give advertisers a private way to reach you. In GitHub go to Settings > Secrets and variables >
   Actions > Variables and add `ADVERTISE_CONTACT_URL` = a form link (https://, e.g. a free Google Form) or a
   `mailto:` address you are happy to show publicly. Until then the "Ask about sponsoring" button on
   `advertise.html` opens a pre-filled public GitHub issue, and GitHub emails you about it.
