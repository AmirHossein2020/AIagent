# Foxglove Books

A neighbourhood bookshop with a tight catalogue and hand-written notes on every title.

- category: **storefront** (inferred, confidence 0.89)
- brief: `8879c73b00ea45f4` · version `website-inspired/1.0`
- pages: 4
- inspired by the structure of: `https://books.toscrape.com/` (no content, brand or asset shared)

## Routes

- `/` — Foxglove Books — Find the next book you will press on a friend.
- `/catalogue/` — The shelves
- `/about/` — About the shop
- `/contact/` — Contact

## What works

- **browse_listing** — a searchable, filterable catalogue of the shop's own titles
- **refine_by_category** — filter chips that narrow the catalogue to one shelf
- **add_to_cart** — a local bag that counts items, totals them and can be emptied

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
