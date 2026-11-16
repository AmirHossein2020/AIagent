# Website plan: Welcome to Python org

- source: `https://www.python.org/`  ·  origin: `https://www.python.org`
- reconstruction id: `rec-e475dc0d5c66`  ·  plan id: `wplan-e7cb1f891d2e`  ·  plan_version: 1.0
- built from specification: `f22_audit\python.org\spec\website_spec.json`
- project type: **frontend_only** — frontend_only _(inferred, confidence 0.7)_ — no data surface with write evidence was observed, so no backend is planned
- pages: 4  ·  routes: 4  ·  resources: 0  ·  forms: 4
- validation: valid (0 error(s), 0 warning(s))
- current pipeline can consume this plan: **no** — the domain contract requires at least one resource, and this plan correctly declares none; the F20 shell renders one tab per domain resource and cannot render a plan with none

## Project

- title: Welcome to Python.org _observed_
- purpose: content_site _(inferred, confidence 0.4)_ — 4 of 4 pages classified as content by structural signals
- language: en _observed_
- audience: (none) _unknown_ — no semantic model in Phase 3; audience inference belongs to Phase 4's analyst

## Page inventory

| id | route | title | purpose | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-community` | `/community/` | Our Community \| Python.org | content (inferred) | — | 5 | 1 | 7 |
| `page-jobs` | `/jobs/` | Python Job Board \| Python.org | content (inferred) | — | 5 | 1 | 4 |
| `page-psf-landing` | `/psf-landing/` | Python Software Foundation | content (inferred) | — | 5 | 1 | 4 |
| `page-root` | `/` | Welcome to Python.org | content (inferred) | — | 5 | 1 | 7 |

## Navigation

- primary: 4 destination(s)
  - Python: `/` -> `page-root`
  - Community: `/community/` -> `page-community`
  - Jobs: `/jobs/` -> `page-jobs`
  - PSF: `/psf/` -> unresolved
- footer: 23 destination(s)
  - Community: `/community/` -> `page-community`
  - About: `/about/` -> unresolved
  - Applications: `/about/apps/` -> unresolved
  - Getting Started: `/about/gettingstarted/` -> unresolved
  - Help: `/about/help/` -> unresolved
  - Quotes: `/about/quotes/` -> unresolved
  - Diversity: `/community/diversity/` -> unresolved
  - Forums: `/community/forums/` -> unresolved
  - IRC: `/community/irc/` -> unresolved
  - Mailing Lists: `/community/lists/` -> unresolved
- unresolved in-site destinations: 23
- external destinations (never fetched): 8

## Resources

None. The specification declares no data surface with write evidence, so every page is treated as content rather than a CRUD resource.

## Forms and interactions

- forms observed: 4 (submission: unobserved for every one)
  - `page-community` GET https://www.python.org/search/ — 2 control(s)
  - `page-jobs` GET https://www.python.org/search/ — 2 control(s)
  - `page-psf-landing` GET https://www.python.org/search/ — 2 control(s)
  - `page-root` GET https://www.python.org/search/ — 2 control(s)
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

- 116 entr(y/ies); first 20:
  - [cross_origin] `https://docs.python.org/` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://pypi.org/` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://donate.python.org/` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://www.linkedin.com/company/python-software-foundation/` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://fosstodon.org/@ThePSF` — outside the inspected origin; recorded but never fetched
  - [page_limit] `https://www.python.org/community/irc/` — not inspected: the page budget was reached
  - [cross_origin] `https://twitter.com/ThePSF` — outside the inspected origin; recorded but never fetched
  - [page_limit] `https://www.python.org/accounts/login/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/accounts/signup/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/about/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/about/apps/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/about/quotes/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/about/gettingstarted/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/about/help/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/about` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/downloads/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/downloads/source/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/downloads/windows/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/downloads/macos/` — not inspected: the page budget was reached
  - [page_limit] `https://www.python.org/downloads/android/` — not inspected: the page budget was reached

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

