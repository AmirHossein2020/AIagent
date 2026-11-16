# Phase 5 — First End-to-End Website Reconstruction

**Status: complete.** Two real websites (python.org and mozilla.org, four inspected routes
each) now go from a Phase 3 specification to a built, served, browser-verified application
that is independent of the source site. Every completion criterion is met and evidenced
below.

---

## 1. What was built

```
f22_audit/<site>/spec/website_spec.json            (Phase 3)
        │  website_plan.adapt / validate_plan      (Phase 4)
        ▼
f22_audit/<site>/plan/website_plan.json
        │  website_plan.generate                   (NEW, Phase 5)
        ▼
output/<Project Name>/frontend/                    Vite + React application
        │  npm install (shared dependency store) → npm run build → vite preview
        ▼
        └─ website_plan.verify            (NEW) Playwright/Chromium over the built bundle
```

| file | lines | role |
|---|---|---|
| `website_plan/frontend.py` | 1138 | deterministic renderer: route table (`site.js`), shell (`App.jsx`), one component per page, shared header/nav/footer, section/asset/form blocks, not-found page, design-token CSS |
| `website_plan/generate.py` | 448 | project generation, self-checks, install/build, dev + preview servers |
| `website_plan/verify.py` | 432 | browser verification of the built application, screenshots, JSON/Markdown evidence |
| `test_website_generation.py` | 514 | 44 tests over generation, the shell, the not-found route, provenance and the natural-language regression |

Modified (both changes are the minimum required, and both are justified in §2):

| file | change |
|---|---|
| `core/domain.py` | `contract_from_plan` accepts **zero resources** for a `frontend_only` plan whose `scaffold == "static"`; `DomainContract.resource` returns `""` instead of raising `IndexError` |
| `core/project_workspace.py` | optional `base="output"` argument, so a caller can target another directory instead of post-processing the path |
| `website_plan/__main__.py` | `--generate --install --build --output-root --project-name` |
| `website_plan_tests/fixtures.py` | `unresolved_link_spec()` fixture (uninspected + off-site navigation) |
| `test_website_plan.py` | one Phase 4 assertion updated: the contract no longer raises for a static frontend-only plan (§2), the "nothing invented" guarantee is asserted instead |

Untouched: `agents/*` (all F18–F20 generators), `core/orchestrator.py`, `core/project_contract.py`,
`core/domain.py`'s prose path, Phase 1–4 reports and artifacts, `site_spec/**`, `site_inspection/**`.

## 2. Architectural changes and why they were necessary

**a. A route-driven shell next to the tab-per-resource shell.** Phase 4 measured that the F20
shell draws one tab per resource and therefore cannot render a plan whose pages are routes. The
new shell renders a page per declared route (`#/guides/` → the page declared at `/guides/`), with
one component per page and one shared header/navigation/footer. It is deterministic: no model
writes application code, so the same plan always produces byte-identical files (tested). It is
reachable only from a WebsitePlan; the natural-language pipeline still uses `frontend_runtime` and
`frontend_shell` untouched.

**b. Zero-resource `frontend_only` is now a legal domain contract.** `contract_from_plan` used to
substitute `default_resources(...)` for any plan without resources, which for a documentation site
invents a table. The change is opt-in on `scaffold == "static"` — a value the prose planner never
emits (its plans are `"crud"` or `"minimal"`), so natural-language generation keeps its resource in
every case. This is the one place where an existing contract was changed; it is isolated to the
empty branch and pinned by four regression tests, including one proving that even with
`scaffold == "static"` a full-stack plan still gets its resource.

**c. Generation reuses the existing infrastructure instead of a new pipeline.** `ProjectWorkspace`
for the directory, `TemplateGeneratorAgent.generate_react()` for the React/Vite manifest, and
`FileWriterAgent` for every file (path safety, JSON validation, the same writer F18–F20 use).
Serving reuses `SmokeTester`'s free-port/readiness/PID-scoped shutdown primitives, and dependency
installation reuses the disk-aware store from `f19_browser.staging` because this checkout's source
disk is full (a `node_modules` tree cannot live next to the project). Nothing was forked.

**d. Hashing, not history routing.** Declared routes are addressed as `#/route/` so the built
bundle works on any static host and from `vite preview` without a server rewrite. The declared
route itself is never modified — every page element carries `data-route` with the plan's value,
and the browser test compares the rendered route table to the plan's.

## 3. Route-driven shell: the contract

| requirement | implementation | evidence |
|---|---|---|
| render pages by declared routes | `site.js` route table + `App.jsx` registry keyed by plan page id | browser: 4/4 routes render, route table equals the plan (check `route table matches the plan`) |
| navigate between inspected pages | `SiteNav` renders `<a href={href(item.route)} data-route=…>` for resolved items; hashchange drives the shell | browser: clicks reach `/community/`, `/jobs/` and the page id changes |
| page-specific sections/components | one `pages/<Page>.jsx` per declared page, reading its own plan data through `PageLayout` → `SectionBlock` | generated files + section counts in `site.js` |
| shared header/nav/footer | `SiteHeader` / `SiteFooter` / `SiteNav`, rendered once by `App` for every route | browser: `header=1 primary nav=1 footer=1` on the rendered page |
| unresolved + external links without invented destinations | unresolved → `<span aria-disabled data-unresolved>` (never an anchor); external → the observed URL with `target="_blank" rel="noopener noreferrer"` | browser: 23 unresolved non-links on python.org with 0 invented relative hrefs; 8 external links with their observed URLs |
| sensible not-found route | `NotFoundPage` lists the inspected routes and links home | browser: `#/this-route-was-never-inspected/` renders `data-page-id="not-found"` and keeps the hash |
| no tabs, no CRUD screens | no `App` state machine over resources, no `api.js`, no `*Form/List/Item` screens | `check_project` + browser network log (no request leaves the local server) |

## 4. Real reconstructions

Command (each site):

```
python -m website_plan f22_audit/<site>/spec/website_spec.json \
    --out f22_audit/<site>/plan --generation-plan --generate --build
python -m website_plan.verify f22_audit/<site>/plan/website_plan.json \
    --project "output/<Project Name>" --screenshots f22_audit/<site>/verification/screenshots
```

| site | pages reconstructed | routes | generated at | install | build | browser |
|---|---|---|---|---|---|---|
| `https://www.python.org/` | 4/4 | `/`, `/community/`, `/jobs/`, `/psf-landing/` | `output/Welcome to Python org` | passed (linked store `999f591b04a1c131`) | passed, 1.45 s | **24/24 checks passed** |
| `https://www.mozilla.org/` | 4/4 | `/`, `/en-US/`, `/en-US/products/`, `/en-US/privacy/websites/cookie-settings/` | `output/Internet for people not profit Mozilla Global` | passed (same store) | passed, 1.43 s | **23/23 checks passed** |

Build output (the served artifact, not the dev server): `dist/index.html` +
`dist/assets/index-*.css` (3.7 KB) + `dist/assets/index-*.js` (160.1 KB / 171.6 KB).

Each project is 22 source files: `package.json`, `vite.config.js`, `index.html`, `main.jsx`,
`App.jsx`, `App.css`, `site.js`, `router.js`, 7 shared components, `NotFoundPage.jsx`, one page
component per declared page, `README.md` and a copy of the plan (`website_plan.json`).

Verification artifacts: [python.org report](f22_audit/python.org/verification/report.md),
[mozilla.org report](f22_audit/mozilla.org/verification/report.md), with JSON alongside.

## 5. Visual evidence (built bundle, Chromium, 1280×900)

Home and the deepest page of the python.org reconstruction:

![python.org home](f22_audit/python.org/verification/screenshots/page-root.png)

![python.org jobs](f22_audit/python.org/verification/screenshots/page-jobs.png)

Mozilla's product page (external destinations live in the footer; unresolved ones are struck through
and are not links) and the Mozilla home route:

![mozilla.org products](f22_audit/mozilla.org/verification/screenshots/page-en-us-products.png)

![mozilla.org home](f22_audit/mozilla.org/verification/screenshots/page-en-us.png)

What the screenshots show is a truthful structural reconstruction: the site title, the primary
navigation with the current page marked, the page's own heading, its sections in order with their
inferred roles and measured body size, and the images that were observed on that page. They do not
show the source's prose, which the inspection never captured (§7).

## 6. Test results

```
python -m unittest test_website_generation                          Ran 44 tests   OK (skipped=1)
WEBSITE_BROWSER_TEST=1 python -m unittest test_website_generation.BrowserVerificationTests
                                                                   Ran  1 test    OK
python -m unittest test_website_plan test_website_generation test_domain \
                   test_f20_shell test_site_spec test_site_inspection test_scaffold
                                                                   Ran 361 tests  OK (skipped=1)
```

The 44 Phase 5 tests cover, in the order the milestone asks for:

| requirement | tests |
|---|---|
| multiple routes and page rendering | `RouteRenderingTests` (5) |
| navigation between internal pages | `NavigationTests` (4) |
| shared layout rendering | `SharedLayoutTests` (4) |
| frontend-only with zero resources | `FrontendOnlyZeroResourceTests` (4) + contract tests |
| projects with declared resources | `DeclaredResourceTests` (3) |
| unknown and unresolved routes | `UnknownAndUnresolvedRouteTests` (3) |
| page ids and route mappings preserved | `RouteRenderingTests`, `SelfCheckTests`, `DeterminismTests` |
| no invented resources or destinations | `FrontendOnlyZeroResourceTests`, `FidelityProtectionTests` (5), `SelfCheckTests` (5) |
| natural-language regression | `NaturalLanguageRegressionTests` (5) |

**Skipped:** `BrowserVerificationTests` (browser, builds and drives the fixture project) is
opt-in through `WEBSITE_BROWSER_TEST=1` because it needs Node and a Chromium-based browser; it was
run once during this phase and passed. `test_f18_frontend_runtime.py` and `test_router.py` collect
0 tests under `unittest` (pytest-style), so they are neither claimed as passing nor broken.
`test_smoke.py` / `test_reliability.py` need a live Groq key and were not run.

The browser evidence for the two real reconstructions is a separate, explicit run of
`website_plan.verify` per site (24 and 23 checks), because those are the artifacts under review and
they must be verified as built output.

## 7. Known fidelity gaps (not implemented behaviour)

1. **Body copy is not reproduced.** Phase 3 records section structure (role, heading, text length,
   link count), not text. Sections therefore render their heading and their measured body size.
   Reconstructing prose needs a content-extraction phase; nothing was invented to fill the gap.
2. **Images are alt-text placeholders.** Each observed image renders as a labelled placeholder that
   records its source URL in a caption, so the app makes **no** request to the source site at
   runtime (asserted in the browser network log). Asset mirroring/download is not implemented.
3. **Fonts are referenced, not shipped.** The observed font stack is used; families not installed
   locally fall back (`"Mozilla Text"` → Helvetica/Arial).
4. **Design tokens are partially applied.** Surface, text, accent and a readable secondary colour
   drive the stylesheet; spacing, type scale, breakpoints and dark mode from the plan are not yet
   rendered.
5. **Forms show their controls and admit they are inert.** Submission, validation and server
   effects were never observed, so submitting shows a statement and sends nothing. No backend
   behaviour is invented.
6. **Uninspected pages stay unresolved.** A destination that was never crawled is rendered as a
   non-link with a reason (23 on python.org, 15 on mozilla.org), not as a page or a guess.
7. **Per-page body-class / hero styling is not reproduced.** Pages share one layout; page-specific
   section roles are rendered as section classes, not as the source's own composition.
8. **Dynamic routes are not modelled.** `/jobs/` is a page; a hypothetical `/jobs/{id}` has no
   representation.
9. **The F20 shell and the WebsitePlan shell coexist.** A WebsitePlan with resources still
   generates a page-based site (the resources are recorded in `site.js`, not turned into screens);
   combining route-driven pages with resource CRUD screens is future work.
10. **Phase 4's report** states that `contract_from_plan` raises for a resource-free plan. That
    was true in Phase 4 and is intentionally superseded here by the opt-in static scaffold; the
    Phase 4 report was left unmodified as the historical record of that milestone.

## 8. Completion criteria

| # | criterion | status |
|---|---|---|
| 1 | a real website's validated WebsitePlan produces a generated project | **met** — python.org and mozilla.org, 4 pages each |
| 2 | the project installs and builds successfully | **met** — `npm install` (store-linked) and `npm run build` pass for both |
| 3 | multiple original routes render in the generated application | **met** — 4/4 declared routes each, checked in Chromium against the built bundle |
| 4 | internal navigation works | **met** — clicking a navigation item changes the route and the rendered page id |
| 5 | browser tests verify the generated application | **met** — 24/24 and 23/23 checks, screenshots per route |
| 6 | no invented CRUD resources appear in a frontend-only website | **met** — 0 resources, no `api.js`, no `fetch`, no request beyond the local server |
| 7 | existing natural-language generation tests remain healthy | **met** — the whole 361-test offline suite passes, including `test_domain` and `test_f20_shell` |

**Verdict: Phase 5 is complete.** A public website URL, through the existing inspection and
planning pipeline, now produces an independent, runnable, route-complete application, and what that
application does *not* reconstruct is stated rather than simulated.
