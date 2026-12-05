# Website plan: dukadoll com

- source: `https://dukadoll.com/`  ·  origin: `https://dukadoll.com`
- reconstruction id: `rec-babaab59c77e`  ·  plan id: `wplan-08d17fbbf9cc`  ·  plan_version: 1.0
- built from specification: `f23_audit\dukadoll.com\inspection\inspection.json`
- project type: **frontend_only** — frontend_only _(inferred, confidence 0.7)_ — no data surface with write evidence was observed, so no backend is planned
- pages: 8  ·  routes: 8  ·  resources: 0  ·  forms: 0
- validation: valid (0 error(s), 0 warning(s))
- current pipeline can consume this plan: **no** — the domain contract requires at least one resource, and this plan correctly declares none; the F20 shell renders one tab per domain resource and cannot render a plan with none

## Project

- title: خرید عروسک دست‌ساز و باکس هدیه | عروسک‌های دوکا _observed_
- purpose: content_site _(inferred, confidence 0.4)_ — 3 of 8 pages classified as content by structural signals
- language: fa _observed_
- audience: (none) _unknown_ — no semantic model in Phase 3; audience inference belongs to Phase 4's analyst

## Page inventory

| id | route | title | purpose | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-blog` | `/blog` | مجله دوکا \| راهنمای انتخاب عروسک و هدیه | content (inferred) | page-root | 2 | 0 | 2 |
| `page-customize` | `/customize` | باکستو بچین \| عروسک و لوازم دوکا | unknown (unknown) | page-root | 3 | 0 | 2 |
| `page-duka-game` | `/duka-game` | دوکا بازی \| پرو لباس و چیدن باکس عروسک | unknown (unknown) | page-root | 3 | 0 | 0 |
| `page-products-doll-bedding` | `/products/doll-bedding` | سرویس خواب عروسک \| تشک و رختخواب عروسک دوکا | unknown (unknown) | page-root | 3 | 0 | 2 |
| `page-products-doll-clothes` | `/products/doll-clothes` | خرید لباس عروسک؛ پیراهن، بیلر و پالتو \| دوکا | content (inferred) | page-root | 3 | 0 | 2 |
| `page-products-dolls` | `/products/dolls` | خرید عروسک دست‌ساز ایرانی؛ مدل‌ها و قیمت \| دوکا | unknown (unknown) | page-root | 3 | 0 | 2 |
| `page-ready-boxes` | `/ready-boxes` | خرید باکس هدیه عروسک؛ مدل‌های آماده و قیمت \| دوکا | content (inferred) | page-root | 5 | 0 | 2 |
| `page-root` | `/` | خرید عروسک دست‌ساز و باکس هدیه \| عروسک‌های دوکا | unknown (unknown) | — | 2 | 0 | 2 |

## Navigation

- primary: 8 destination(s)
  - خانه: `/` -> `page-root`
  - مجله دوکا: `/blog` -> `page-blog`
  - باکس اختصاصی شما: `/customize` -> `page-customize`
  - دوکا بازی: `/duka-game` -> `page-duka-game`
  - سرویس خواب عروسک: `/products/doll-bedding` -> `page-products-doll-bedding`
  - لباس عروسک: `/products/doll-clothes` -> `page-products-doll-clothes`
  - عروسک دست‌ساز: `/products/dolls` -> `page-products-dolls`
  - باکس آماده: `/ready-boxes` -> `page-ready-boxes`
- footer: 3 destination(s)
  - بلاگ: `/blog` -> `page-blog`
  - درباره ما: `/about` -> unresolved
  - راهنمای خرید: `/buying-guide` -> unresolved
- unresolved in-site destinations: 2
- external destinations (never fetched): 2

## Resources

None. The specification declares no data surface with write evidence, so every page is treated as content rather than a CRUD resource.

Entities deliberately not turned into resources:
  - `product`: no evidence-backed field could be mapped to a supported type

## Forms and interactions

- forms observed: 0 (submission: unobserved for every one)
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

- 105 entr(y/ies); first 20:
  - [cross_origin] `https://trustseal.enamad.ir/?id=704670&Code=SXvpQL7jUXxuBSNW7IaX18xblQriaFCU` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://xoagency.ir/` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://www.instagram.com/duka_doll?igsh=azA3b3M0NzFkeDU=` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://t.me/duka_doll` — outside the inspected origin; recorded but never fetched
  - [page_limit] `https://dukadoll.com/about` — not inspected: the page budget was reached
  - [page_limit] `https://dukadoll.com/buying-guide` — not inspected: the page budget was reached
  - [cross_origin] `https://trustseal.enamad.ir/?id=704670&Code=SXvpQL7jUXxuBSNW7IaX18xblQriaFCU` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://xoagency.ir/` — outside the inspected origin; recorded but never fetched
  - [depth] `https://dukadoll.com/product/mahrokh-olive-doll-brown-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [depth] `https://dukadoll.com/product/ana-doll-brown-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [depth] `https://dukadoll.com/product/goli-doll-pink-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [depth] `https://dukadoll.com/product/kamand-doll-black-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [depth] `https://dukadoll.com/product/asal-doll-honey-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [depth] `https://dukadoll.com/product/mahrokh-henna-doll-brown-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [depth] `https://dukadoll.com/product/avish-doll-pink-silky-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [depth] `https://dukadoll.com/product/sormeh-doll-black-silky-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [depth] `https://dukadoll.com/product/elsa-doll-blond-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
  - [cross_origin] `https://trustseal.enamad.ir/?id=704670&Code=SXvpQL7jUXxuBSNW7IaX18xblQriaFCU` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://xoagency.ir/` — outside the inspected origin; recorded but never fetched
  - [depth] `https://dukadoll.com/ready-boxes/mahrokh-summer-nights-set` — not inspected: beyond the configured crawl depth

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

