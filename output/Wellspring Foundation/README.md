# Wellspring Foundation

A foundation that backs neighbourhood projects with money, time and introductions.

- category: **organisation website** (inferred, confidence 0.71)
- brief: `ab0bd378336c2881` · version `website-inspired/1.0`
- pages: 4
- inspired by the structure of: `https://www.mozilla.org/` (no content, brand or asset shared)

## Routes

- `/` — Wellspring Foundation — Small grants, long relationships.
- `/programmes/` — Programmes
- `/about/` — About
- `/contact/` — Contact

## What works

- **browse_listing** — a programme overview page with its own sections
- **newsletter** — a validated email field that confirms in the page
- **faq_toggle** — expandable questions on the programmes and about pages

Everything interactive runs in the browser: search and filters match the site's own
data, sorting reorders it, the bag and the reading list live in component state, and
forms validate locally. There is no API, no account and no payment integration.

## Run

```
cd frontend
npm install
npm run dev
```

Routes are hash routes: `/#/catalogue/` renders the page declared at `/catalogue/`.

## Provenance

See `website_brief.json`: it records which facts about the reference were observed,
which were inferred (with their confidence), which workflows the reference exposed,
and which decisions were made for this new site. The reference's text, name, logo,
images and fonts are not used anywhere in this project.

## Sample content

- Catalogue entries, prices and reader quotes are sample content for a demonstration site.
- The bag is kept in this browser tab; no order is placed and no payment is taken.
- Forms validate in the browser and keep their input on the page; no server is connected.
