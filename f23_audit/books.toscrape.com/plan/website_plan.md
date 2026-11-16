# Website plan: All products Books to Scrape - Sandbox

- source: `https://books.toscrape.com/`  ·  origin: `https://books.toscrape.com`
- reconstruction id: `rec-a38d8a7dfa90`  ·  plan id: `wplan-0aece51ec876`  ·  plan_version: 1.0
- built from specification: `f23_audit\books.toscrape.com\spec\website_spec.json`
- project type: **frontend_only** — frontend_only _(inferred, confidence 0.7)_ — no data surface with write evidence was observed, so no backend is planned
- pages: 8  ·  routes: 8  ·  resources: 0  ·  forms: 48
- validation: valid (0 error(s), 8 warning(s))
- current pipeline can consume this plan: **no** — the domain contract requires at least one resource, and this plan correctly declares none; the F20 shell renders one tab per domain resource and cannot render a plan with none

## Project

- title: All products | Books to Scrape - Sandbox _observed_
- purpose: listing_site _(inferred, confidence 0.4)_ — 8 of 8 pages classified as listing by structural signals
- language: en-us _observed_
- audience: (none) _unknown_ — no semantic model in Phase 3; audience inference belongs to Phase 4's analyst

## Page inventory

| id | route | title | purpose | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-catalogue-category-books-1-index-html` | `/catalogue/category/books_1/index.html` | Books \| Books to Scrape - Sandbox | listing (inferred) | page-root | 3 | 6 | 3 |
| `page-catalogue-category-books-classics-6-index-html` | `/catalogue/category/books/classics_6/index.html` | Classics \| Books to Scrape - Sandbox | listing (inferred) | page-root | 3 | 6 | 3 |
| `page-catalogue-category-books-historical-fiction-4-in` | `/catalogue/category/books/historical-fiction_4/index.html` | Historical Fiction \| Books to Scrape - Sandbox | listing (inferred) | page-root | 3 | 6 | 3 |
| `page-catalogue-category-books-mystery-3-index-html` | `/catalogue/category/books/mystery_3/index.html` | Mystery \| Books to Scrape - Sandbox | listing (inferred) | page-root | 3 | 6 | 3 |
| `page-catalogue-category-books-sequential-art-5-index` | `/catalogue/category/books/sequential-art_5/index.html` | Sequential Art \| Books to Scrape - Sandbox | listing (inferred) | page-root | 3 | 6 | 3 |
| `page-catalogue-category-books-travel-2-index-html` | `/catalogue/category/books/travel_2/index.html` | Travel \| Books to Scrape - Sandbox | listing (inferred) | page-root | 3 | 6 | 3 |
| `page-index-html` | `/index.html` | All products \| Books to Scrape - Sandbox | listing (inferred) | page-root | 3 | 6 | 4 |
| `page-root` | `/` | All products \| Books to Scrape - Sandbox | listing (inferred) | — | 3 | 6 | 4 |

## Navigation

- primary: 1 destination(s)
  - Books to Scrape: `/index.html` -> `page-index-html`
- footer: 0 destination(s)
- unresolved in-site destinations: 0
- external destinations (never fetched): 0

## Resources

None. The specification declares no data surface with write evidence, so every page is treated as content rather than a CRUD resource.

## Forms and interactions

- forms observed: 48 (submission: unobserved for every one)
  - `page-catalogue-category-books-1-index-html` GET https://books.toscrape.com/catalogue/category/books_1/index.html — 0 control(s)
  - `page-catalogue-category-books-1-index-html` GET https://books.toscrape.com/catalogue/category/books_1/index.html — 1 control(s)
  - `page-catalogue-category-books-1-index-html` GET https://books.toscrape.com/catalogue/category/books_1/index.html — 1 control(s)
  - `page-catalogue-category-books-1-index-html` GET https://books.toscrape.com/catalogue/category/books_1/index.html — 1 control(s)
  - `page-catalogue-category-books-1-index-html` GET https://books.toscrape.com/catalogue/category/books_1/index.html — 1 control(s)
  - `page-catalogue-category-books-1-index-html` GET https://books.toscrape.com/catalogue/category/books_1/index.html — 1 control(s)
  - `page-catalogue-category-books-classics-6-index-html` GET https://books.toscrape.com/catalogue/category/books/classics_6/index.html — 0 control(s)
  - `page-catalogue-category-books-classics-6-index-html` GET https://books.toscrape.com/catalogue/category/books/classics_6/index.html — 1 control(s)
- unobserved: form submission: no form was submitted during inspection, so validation, error surfaces and any server-side effect are unknown
- unobserved: control activation: clicks, toggles, menus and tabs were counted, never exercised
- unobserved: client-side state: tabs, modals, accordions and client routing were not measured
- unobserved: authentication: access-controlled areas were not inspected
- unobserved: data mutation: no create, update or delete was performed, so write behaviour is unknown

## What the current pipeline can do with this plan

- ready: no
  - the domain contract requires at least one resource, and this plan correctly declares none
  - the F20 shell renders one tab per domain resource and cannot render a plan with none
- required in Phase 5: a page-router frontend shell driven by declared routes instead of resources
- required in Phase 5: a domain contract that permits zero-resource, multi-page frontend-only projects

## Unknowns recorded by the plan

- 281 entr(y/ies); first 20:
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/philosophy_7/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/romance_8/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/womens-fiction_9/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/fiction_10/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/childrens_11/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/religion_12/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/nonfiction_13/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/music_14/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/default_15/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/science-fiction_16/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/sports-and-games_17/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/add-a-comment_18/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/fantasy_19/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/new-adult_20/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/young-adult_21/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/science_22/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/poetry_23/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/paranormal_24/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/art_25/index.html` — not inspected: the page budget was reached
  - [page_limit] `https://books.toscrape.com/catalogue/category/books/psychology_26/index.html` — not inspected: the page budget was reached

## Validation

| severity | code | path | message |
|---|---|---|---|
| warning | form.empty | `$.pages[0].forms[0]` | the form declares no controls |
| warning | form.empty | `$.pages[1].forms[0]` | the form declares no controls |
| warning | form.empty | `$.pages[2].forms[0]` | the form declares no controls |
| warning | form.empty | `$.pages[3].forms[0]` | the form declares no controls |
| warning | form.empty | `$.pages[4].forms[0]` | the form declares no controls |
| warning | form.empty | `$.pages[5].forms[0]` | the form declares no controls |
| warning | form.empty | `$.pages[6].forms[0]` | the form declares no controls |
| warning | form.empty | `$.pages[7].forms[0]` | the form declares no controls |

## Invariants

- `INV-PAGES-PRESERVED` (pages.missing_from_plan): every page of the specification appears exactly once, with the same page id and route
- `INV-NO-INVENTED-PAGES` (pages.undeclared): a plan may not contain a page the specification does not declare
- `INV-ROUTES-UNIQUE` (route.duplicate): every route is absolute, unique and names the page that declares it
- `INV-NAV-EXPLICIT` (nav.unlisted_unresolved): every navigation destination is resolved to a declared route or listed as unresolved
- `INV-RESOURCES-DECLARED` (resource.undeclared): every database resource names a specification entity; nothing undeclared is introduced
- `INV-PAGES-NOT-RESOURCES` (resource.page_collision): no resource may collide with a declared page route
- `INV-TYPE-CONSISTENT` (project.type_inconsistent): project_type agrees with the resource inventory (frontend_only has none, full_stack has some)
- `INV-PROVENANCE-KEPT` (provenance.observed_without_evidence): observed and inferred values stay distinguishable and observed values keep their evidence
- `INV-UNKNOWN-STAYS-UNKNOWN` (unknown.promoted): an unexercised form submission is never reported as implemented behaviour
- `INV-ASSET-PROVENANCE` (asset.missing_provenance): every asset reference names the page(s) it was observed on

