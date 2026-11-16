# Website plan: Internet for people not profit Mozilla Global

- source: `https://www.mozilla.org/`  ·  origin: `https://www.mozilla.org`
- reconstruction id: `rec-bb152785d5b3`  ·  plan id: `wplan-2d2de1e1a0a9`  ·  plan_version: 1.0
- built from specification: `f22_audit\mozilla.org\spec\website_spec.json`
- project type: **frontend_only** — frontend_only _(inferred, confidence 0.7)_ — no data surface with write evidence was observed, so no backend is planned
- pages: 4  ·  routes: 4  ·  resources: 0  ·  forms: 6
- validation: valid (0 error(s), 0 warning(s))
- current pipeline can consume this plan: **no** — the domain contract requires at least one resource, and this plan correctly declares none; the F20 shell renders one tab per domain resource and cannot render a plan with none

## Project

- title: Internet for people, not profit — Mozilla Global _observed_
- purpose: form_site _(inferred, confidence 0.4)_ — 3 of 4 pages classified as form by structural signals
- language: en _observed_
- audience: (none) _unknown_ — no semantic model in Phase 3; audience inference belongs to Phase 4's analyst

## Page inventory

| id | route | title | purpose | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-en-us` | `/en-US/` | Mozilla - Internet for people, not profit (US) | form (inferred) | — | 9 | 2 | 2 |
| `page-en-us-privacy-websites-cookie-settings` | `/en-US/privacy/websites/cookie-settings/` | Cookie settings — Mozilla | form (inferred) | page-en-us | 3 | 2 | 2 |
| `page-en-us-products` | `/en-US/products/` | Mozilla’s products — Mozilla (US) — Mozilla | form (inferred) | page-en-us | 3 | 2 | 2 |
| `page-root` | `/` | Internet for people, not profit — Mozilla Global | listing (inferred) | — | 2 | 0 | 2 |

## Navigation

- primary: 10 destination(s)
  - (unlabelled): `/en-US/` -> `page-en-us`
  - All products: `/en-US/products/` -> `page-en-us-products`
  - Products: `/en-US/products/` -> `page-en-us-products`
  - About Mozilla: `/en-US/about/` -> unresolved
  - About us: `/en-US/about/` -> unresolved
  - The Mozilla Manifesto: `/en-US/about/manifesto/` -> unresolved
  - Mozilla Advertising: `/en-US/advertising/` -> unresolved
  - Get Involved: `/en-US/contribute/` -> unresolved
  - Mozilla Monitor: `/en-US/products/monitor/` -> unresolved
  - Mozilla VPN: `/en-US/products/vpn/` -> unresolved
- footer: 9 destination(s)
  - Cookies: `/en-US/privacy/websites/cookie-settings/` -> `page-en-us-privacy-websites-cookie-settings`
  - Leadership: `/en-US/about/leadership/` -> unresolved
  - Legal: `/en-US/about/legal/` -> unresolved
  - Careers: `/en-US/careers/` -> unresolved
  - Contact: `/en-US/contact/` -> unresolved
  - Creative Commons license: `/en-US/foundation/licensing/website-content/` -> unresolved
  - Website Privacy Notice: `/en-US/privacy/websites/` -> unresolved
  - Security: `/en-US/security/` -> unresolved
  - All languages: `/locales/` -> unresolved
- unresolved in-site destinations: 15
- external destinations (never fetched): 34

## Resources

None. The specification declares no data surface with write evidence, so every page is treated as content rather than a CRUD resource.

## Forms and interactions

- forms observed: 6 (submission: unobserved for every one)
  - `page-en-us` POST https://abdri3ttkb.execute-api.us-east-2.amazonaws.com/api/newsletter/mozillaorg — 7 control(s)
  - `page-en-us` GET https://www.mozilla.org/en-US/# — 1 control(s)
  - `page-en-us-privacy-websites-cookie-settings` GET https://www.mozilla.org/en-US/privacy/websites/cookie-settings/ — 5 control(s)
  - `page-en-us-privacy-websites-cookie-settings` GET https://www.mozilla.org/en-US/privacy/websites/cookie-settings/# — 1 control(s)
  - `page-en-us-products` GET ref: <Node> — 11 control(s)
  - `page-en-us-products` GET https://www.mozilla.org/en-US/products/# — 1 control(s)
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

- 137 entr(y/ies); first 20:
  - [cross_origin] `https://www.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
  - [page_limit] `https://www.mozilla.org/en-US/products/vpn/` — not inspected: the page budget was reached
  - [page_limit] `https://www.mozilla.org/en-US/products/monitor/` — not inspected: the page budget was reached
  - [cross_origin] `https://relay.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://developer.mozilla.org/plus?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://www.thunderbird.net/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://tabstack.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://otari.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
  - [page_limit] `https://www.mozilla.org/en-US/about/` — not inspected: the page budget was reached
  - [page_limit] `https://www.mozilla.org/en-US/about/manifesto/` — not inspected: the page budget was reached
  - [page_limit] `https://www.mozilla.org/en-US/contribute/` — not inspected: the page budget was reached
  - [cross_origin] `https://blog.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://www.mozillafoundation.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://www.mozilla.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://mozilla.vc/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
  - [page_limit] `https://www.mozilla.org/en-US/advertising/` — not inspected: the page budget was reached
  - [cross_origin] `https://builders.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
  - [cross_origin] `https://newproducts.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
  - [page_limit] `https://www.mozilla.org/ach/` — not inspected: the page budget was reached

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

