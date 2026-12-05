# Website plan: Card Shop

- source: `https://example.test/`  ·  origin: `https://example.test`
- reconstruction id: `rec-2ed55e8683ac`  ·  plan id: `wplan-ec4acf365328`  ·  plan_version: 1.0
- built from specification: ``
- project type: **frontend_only** — frontend_only _(inferred, confidence 0.7)_ — no data surface with write evidence was observed, so no backend is planned
- pages: 1  ·  routes: 1  ·  resources: 0  ·  forms: 0
- validation: valid (0 error(s), 0 warning(s))
- current pipeline can consume this plan: **no** — the domain contract requires at least one resource, and this plan correctly declares none; the F20 shell renders one tab per domain resource and cannot render a plan with none

## Project

- title: Card Shop _observed_
- purpose: listing_site _(inferred, confidence 0.4)_ — 1 of 1 pages classified as listing by structural signals
- language: en _observed_
- audience: (none) _unknown_ — no semantic model in Phase 3; audience inference belongs to Phase 4's analyst

## Page inventory

| id | route | title | purpose | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-root` | `/` | Card Shop | listing (inferred) | — | 1 | 0 | 1 |

## Navigation

- primary: 1 destination(s)
  - Home: `/` -> `page-root`
- footer: 0 destination(s)
- unresolved in-site destinations: 0
- external destinations (never fetched): 0

## Resources

None. The specification declares no data surface with write evidence, so every page is treated as content rather than a CRUD resource.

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

- 6 entr(y/ies); first 20:
  - [unobserved] `interaction` — not measurable from the inspection
  - [unobserved] `interaction` — not measurable from the inspection
  - [unobserved] `interaction` — not measurable from the inspection
  - [unobserved] `interaction` — not measurable from the inspection
  - [unobserved] `interaction` — not measurable from the inspection
  - [unobserved] `interaction` — not measurable from the inspection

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

