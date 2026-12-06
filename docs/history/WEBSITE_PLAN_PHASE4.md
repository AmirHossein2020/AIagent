# Phase 4 — WebsiteSpec to Planner Integration

**Status: READY for WebsiteSpec planning integration.**
Real Phase 3 artifacts (python.org, mozilla.org, and their live runs) produce valid,
faithful WebsitePlans. The natural-language planner is untouched and still passes its
existing tests. What is **not** ready, and is documented rather than faked, is handing a
resource-free multi-page plan to today's generator — that is Phase 5.

---

## 1. Adapter architecture

```
f22_audit/<site>/spec/website_spec.json        (Phase 3, unchanged)
        │
        ▼
website_plan/adapter.py     adapt(spec) ───────────► WebsitePlan   (deterministic, no LLM)
        │                                             ├─ pages, routes, navigation
        │                                             ├─ components, design, assets
        │                                             ├─ forms, interactions, unknowns
        │                                             └─ resources (only with write evidence)
        ▼
website_plan/validator.py   validate_plan(plan, spec=None) ──► PlanReport (structured issues)
        │
        ├── website_plan/report.py    to_markdown / to_json / write_artifacts
        │
        └── website_plan/planner.py   to_generation_plan(plan) ──► PlannerAgent plan dict
                                      pipeline_readiness(plan)  ──► what today's pipeline can do
                                      assert_pipeline_ready(plan)──► refuses instead of inventing
```

Design rules the implementation holds to:

* **One input, one source of truth.** The adapter consumes only a *validated* WebsiteSpec.
  `adapt()` runs Phase 3's `validate_spec()` first and raises `PlanBuildError("invalid_spec", …)`
  rather than carrying unvalidated evidence into a plan that claims to be verified.
* **No language model.** Every value is either copied from the specification or emitted as an
  explicit unknown. The same spec always produces byte-identical JSON (tested).
* **No new crawler, no new builder.** The CLI's URL form reuses `site_inspection.inspect_site`
  and `site_spec.build_spec`; the adapter re-implements neither.
* **No parallel architect or generator.** `website_plan` imports `core.domain` (pluralisation,
  name rules, scalar types) and `site_inspection.model` (fact/basis vocabulary) only. It does not
  import `core.project_contract`, and that is asserted by a test.

Module responsibilities:

| file | lines | responsibility |
|---|---|---|
| `website_plan/adapter.py` | 544 | `WebsiteSpec` → `WebsitePlan`; page entries, routes, navigation, components, assets, tokens, forms, resources, capabilities, unknowns |
| `website_plan/validator.py` | 524 | independent validation of a plan, optionally *against* its specification; `PlanIssue`/`PlanReport` with `$.` paths and stable codes |
| `website_plan/planner.py` | 259 | `INVARIANTS`, `describe()`, `to_generation_plan()`, `pipeline_readiness()`, `assert_pipeline_ready()` |
| `website_plan/report.py` | 197 | `website_plan.json`, `website_plan.md`, `plan_validation.json` |
| `website_plan/__main__.py` | 171 | `python -m website_plan <spec-or-url> [--out DIR] [--generation-plan] [--json]` |
| `website_plan/__init__.py` | 45 | public surface |

## 2. Planner integration design

The existing Planner has two properties that make it wrong for URL input, and both are in
`core/project_contract.validate_plan`:

1. **`classify_project_type(request)`** decides the project type by matching words in a sentence.
   A description of a documentation site ("…4 page(s): /community/, /jobs/…") classifies as
   `full_stack` because no frontend/backend keyword matches — the default branch.
2. **`uncovered_request_entities(request, resources)`** rejects a plan whose resources do not
   lexically cover every plural noun in the request. For a website this either forces a table per
   noun or rejects a perfectly faithful plan.

Phase 4 therefore adds a **distinct structured path** and never calls that function:

* `to_generation_plan(plan)` validates the WebsitePlan with `website_plan.validate_plan` (not the
  prose contract), then emits the *same plan shape* `PlannerAgent.create_blueprint` consumes:
  `project_name`, `description`, `project_type`, `resource`, `resources`, `domain_planned`,
  `dropped_scope`, `scaffold`, `backend_tasks`, `frontend_tasks` — plus one additive key
  `website` carrying the page inventory a CRUD-shaped plan cannot express.
* `project_type` is **declared by the plan** (`frontend_only` / `full_stack`) and never inferred
  from the description.
* `description` is derived from the plan (`describe()`), never the URL. It names the page count
  and routes: `"Reconstruct Welcome to Python org as a frontend_only application from a
  validated website specification. 4 page(s): /community/, /jobs/, /psf-landing/, /. no database
  resources: …"`.
* `scaffold` is `"crud"` when resources exist and `"static"` when they do not — an explicit value
  rather than something a later stage re-derives lexically.
* `pipeline_readiness(plan)` states, before anything is generated, whether today's orchestrator
  can consume the plan, and `assert_pipeline_ready(plan)` raises `PlanBuildError("pipeline_incompatible")`
  instead of letting `contract_from_plan` substitute a default resource.

The result for a resource-free site, measured (not asserted by hand):

```
to_generation_plan(docs)            → resources: [], domain_planned: False
project_contract.validate_plan(...) → invents 1 resource from the description (domain_planned: False)
contract_from_plan(to_generation_plan(docs)) → DomainContractError: resource '<empty>' must be a snake_case name
contract_from_plan(to_generation_plan(dashboard)) → customer, order   (exactly the planned resources)
```

The first three lines are why the structured path exists; the fourth is why existing CRUD
projects keep working through it unchanged.

### Invariants

`website_plan.planner.INVARIANTS` states each promise together with the validator code that
enforces it, so "we promise X" and "X is checked" cannot drift apart. A test asserts every named
code is actually emitted somewhere in `validator.py`.

| invariant | statement | enforced by |
|---|---|---|
| `INV-PAGES-PRESERVED` | every spec page appears exactly once with the same id and route | `pages.missing_from_plan` |
| `INV-NO-INVENTED-PAGES` | no page exists that the specification does not declare | `pages.undeclared` |
| `INV-ROUTES-UNIQUE` | every route is absolute, unique and names the page that declares it | `route.duplicate` |
| `INV-NAV-EXPLICIT` | every destination is resolved to a declared route or listed as unresolved | `nav.unlisted_unresolved` |
| `INV-RESOURCES-DECLARED` | every resource names a spec entity; nothing undeclared is introduced | `resource.undeclared` |
| `INV-PAGES-NOT-RESOURCES` | no resource collides with a declared page route | `resource.page_collision` |
| `INV-TYPE-CONSISTENT` | `project_type` agrees with the resource inventory, both directions | `project.type_inconsistent` |
| `INV-PROVENANCE-KEPT` | observed/inferred stay distinguishable; observed keeps its evidence | `provenance.observed_without_evidence` |
| `INV-UNKNOWN-STAYS-UNKNOWN` | an unexercised form submission is never reported as implemented | `unknown.promoted` |
| `INV-ASSET-PROVENANCE` | every asset names the page(s) it was observed on | `asset.missing_provenance` |

## 3. WebsitePlan schema (`plan_version` 1.0)

| key | contents |
|---|---|
| `plan_version`, `adapter` | `"1.0"`, `"website_plan/1.0"` |
| `source` | `spec_version`, `reconstruction_id`, `url`, `final_url`, `origin`, `authorized_by`, `inspection_artifacts`, `spec_provenance`, `plan_id` (`wplan-<sha256[:12]>` over origin + reconstruction id + sorted page ids) |
| `project` | `name`, `project_type`, `type_basis {value, basis, confidence, note}`, `title`, `purpose`, `language`, `audience`, `scope {pages, resources, forms, components, has_backend_evidence}` |
| `pages[]` | `id`, `route`, `url`, `title {value,basis,evidence}`, `purpose {…}`, `parent_id`, `depth`, `layout {…}`, `sections[] {order, role, heading, component_id, text_length, link_count}`, `components[]`, `forms[]`, `collections[]`, `assets {images, stylesheets, icons}`, `interactions {observed_counts, candidates}`, `responsive`, `screenshot` |
| `routes[]` | `path`, `page_id`, `url`, `basis`, `evidence` |
| `navigation` | `primary[]`, `footer[]`, `unresolved[]`, `external[]`, `parents{}`, `route_tree` — items carry `label`, `target`, `route`, `page_id`, `resolved`, `basis`, `evidence`, and `reason` when unresolved |
| `components[]` | `id`, `kind`, `page_ids[]`, `labels[]`, `link_count`, `grouping {value,basis}`, `evidence` |
| `design.tokens` | `palette_roles`, `palette_raw`, `shared_colours`, `page_specific_colours`, `type_scale`, `font_stacks`, `radii`, `breakpoints`, `dark_mode` (carried verbatim when the spec has them) |
| `assets` | `images[]`, `stylesheets[]`, `icons[]`, `fonts[]`, `font_families[]`, `note` — every entry keeps `source_pages[]` and `evidence[]` |
| `resources[]` | `name`, `api_path`, `page`, `components`, `fields[{name,type,required}]` — the shape `core.domain` already accepts |
| `resource_evidence{}` | per resource: `basis`, `confidence`, `evidence_surfaces[]`, `crud{}`, `source_pages[]`, `route_collisions[]`, `unmapped_fields[]` |
| `unmapped_entities{}` | entities deliberately **not** turned into resources, with `reason`, `fields[]` (dropped), `mapped_fields[]`, `evidence_surfaces[]` |
| `unknowns[]` | `{scope, reason, detail, impact}` from the spec's gaps plus unobserved interactions |
| `unobserved_behaviour[]` | the five behaviours a crawl cannot measure (submission, activation, client state, auth, mutation) |
| `capabilities` | `multi_page`, `page_count`, `resource_count`, `requires_page_router`, `requires_data_backend`, `current_shell_support {supported, basis, confidence, reason, limitation}` |
| `provenance_summary` | copied from the spec |

## 4. Page / resource separation

A page is never a resource. The only route from a specification to a `resource` is:

1. the specification declares an entity in `spec["entities"]` (Phase 3's bridge over observable
   data surfaces — the adapter never invents an entity);
2. the entity survives the resource-name contract (`snake_case`, `NAME_RE`);
3. at least one field maps to a supported scalar type with `basis` ∈ {observed, inferred};
4. **the entity declares a write operation** — `create`, `edit` or `delete` in `crud_evidence`.

Rule 4 is the important one. A table on a page proves the site *displays* data; it does not prove
the site *stores* it. Requiring a write affordance is what stops a documentation site, a marketing
site, a content site and a read-only report page from becoming CRUD applications.

Anything rejected at any step is recorded in `unmapped_entities` with a reason and, where useful,
the field names that *would* have mapped — so a reader sees what was considered and why it was
declined. Fields whose declared type is unsupported are dropped with their type recorded in
`resource_evidence[...].unmapped_fields`.

Pages, components and resources stay three separate keys: `pages[]` describes *where* something is,
`components[]` describes *what is shared across* pages, `resources[]` describes *what is stored*.

## 5. Project type handling

* `full_stack` when at least one evidence-backed resource exists — with `type_basis` recording
  confidence and the note that no backend behaviour beyond those operations is planned.
* `frontend_only` when none does.
* The type is **declared, basis-tagged and validated**, never re-derived from prose. The validator
  rejects both directions of mismatch (`frontend_only` with resources, `full_stack` without) and any
  other type string.
* `api_only` cannot arise from a reconstruction: a specification is a description of rendered
  pages, not a request for a headless API.

## 6. Validation rules

`validate_plan(plan, spec=None)` never raises for a bad plan; it returns a `PlanReport` whose issues
carry `severity`, stable `code`, `$`-JSON-path and an actionable message. Standalone checks, then
spec-relative checks when `spec` is supplied.

| group | codes |
|---|---|
| schema | `schema.plan_type`, `schema.version`, `schema.missing_key`, `schema.pages`, `schema.routes`, `schema.resources` |
| pages | `page.type`, `page.missing_id`, `page.duplicate_id`, `page.missing_route`, `page.invalid_route`, `page.url_scheme`, `page.parent_unknown` |
| routes | `route.type`, `route.invalid`, `route.duplicate`, `route.unknown_page`, `route.page_mismatch`, `route.missing_from_plan` |
| navigation | `nav.missing`, `nav.item_type`, `nav.missing_target`, `nav.unknown_page_id`, `nav.route_unknown`, `nav.route_page_mismatch`, `nav.resolved_page_left_unresolved`, `nav.unlisted_unresolved` |
| components | `component.type`, `component.missing_id`, `component.duplicate_id`, `component.pages`, `ref.component_page_unknown` |
| assets | `asset.missing`, `asset.entry_type`, `asset.missing_url`, `asset.duplicate`, `asset.missing_provenance`, `asset.unknown_source_page` |
| evidence | `evidence.type`, `evidence.unknown_kind`, `evidence.empty_ref`, `evidence.unknown_page` |
| provenance | `provenance.missing_basis`, `provenance.basis`, `provenance.basis_changed`, `provenance.observed_without_evidence`, `provenance.inferred_without_confidence`, `provenance.confidence_range` |
| resources | `resource.type`, `resource.name`, `resource.duplicate`, `resource.page_collision`, `resource.no_fields`, `resource.field_type`, `resource.field_name`, `resource.duplicate_field`, `resource.field_unknown_type`, `resource.undeclared`, `resource.field_undeclared` |
| project | `project.name`, `project.type`, `project.type_inconsistent` |
| capabilities / unknowns | `capabilities.resource_count`, `capabilities.page_count`, `capabilities.backend`, `capabilities.shell`, `unknown.missing`, `unknown.promoted`, `form.empty` |

`unknown.promoted` fires on the single most important property of this artifact: a form's
`submission` must stay `{value: "unobserved", basis: "unknown"}` until something actually submits it.

## 7. Exact files changed

Added (nothing existing was edited in this phase):

| file | lines |
|---|---|
| `website_plan/__init__.py` | 45 |
| `website_plan/adapter.py` | 544 |
| `website_plan/validator.py` | 524 |
| `website_plan/planner.py` | 259 |
| `website_plan/report.py` | 197 |
| `website_plan/__main__.py` | 171 |
| `website_plan_tests/__init__.py` | 1 |
| `website_plan_tests/fixtures.py` | 368 |
| `test_website_plan.py` | 978 |
| `f22_audit/{python.org,mozilla.org,live_python,live_mozilla}/plan/website_plan.json` | generated |
| `…/plan/website_plan.md` | generated |
| `…/plan/plan_validation.json` | generated |
| `…/plan/planner_input.json` | generated |

Unchanged, deliberately: `core/project_contract.py`, `core/domain.py`, `core/orchestrator.py`,
`agents/planner.py`, `agents/manager.py`, `agents/architecture.py`, `agents/frontend_shell.py`,
`agents/validator.py`, `site_spec/**`, `site_inspection/**`, all `f2*_audit` Phase 1–3 artifacts,
and every generated project under `output/`. `git status` for those paths shows only the
pre-existing modifications that were present when this phase started.

## 8. Automated test results

```
python -m unittest test_website_plan                       Ran 95 tests   OK
```

Coverage of the twelve required cases (each is a named test or a small class):

| # | case | tests |
|---|---|---|
| 1 | documentation site, many pages, no resources | `DocumentationSiteTests` (8) |
| 2 | marketing site: landing / about / contact | `MarketingSiteTests` (3) |
| 3 | content site with article pages | `ContentSiteTests` (2) |
| 4 | dashboard with real data resources | `DashboardTests` (6) |
| 5 | form without backend evidence | `FormWithoutBackendTests` (3) |
| 6 | unresolved external and internal links | `NavigationTests` (6) |
| 7 | inferred page purposes | `ProvenanceTests` (7) |
| 8 | missing metadata | `AdapterContractTests.test_missing_title_falls_back_to_the_host_and_says_so`, `ProvenanceTests.test_inferred_purpose_keeps_its_confidence` |
| 9 | protection against invented resources | `InventionProtectionTests` (12) |
| 10 | protection against undeclared routes | `InventionProtectionTests`, `ProjectTypeTests` |
| 11 | preservation of page ids and navigation | `DocumentationSiteTests`, `DashboardTests`, `StructuredPlannerTests` (11) |
| 12 | natural-language planner regressions | `NaturalLanguagePlannerRegressionTests` (7) |

Fixtures are both kinds: synthetic specifications built through **Phase 3's own builder** from
inspection-shaped input (`docs`, `marketing`, `content`, `dashboard`, `read_only_surface`,
`unsupported_field`, `missing_metadata`, `speculative_purpose`) and the four real artifacts on disk
(`RealSpecificationTests`, skipped only if the files are absent).

Existing suites, re-run unchanged:

```
test_site_spec               Ran 58 tests   OK
test_site_inspection         Ran 91 tests   OK
test_f20_shell               Ran 31 tests   OK
test_domain                  Ran 28 tests   OK
test_scaffold                Ran 14 tests   OK
                                        -------------
                                222 tests, all OK
```

`test_f18_frontend_runtime.py` and `test_router.py` collect 0 tests under `unittest` (they are
pytest-style function tests), so they are neither claimed as passing nor as broken here.
`test_smoke.py` / `test_reliability.py` need a live Groq key and were not run.

## 9. Real WebsiteSpec planning results

Command: `python -m website_plan f22_audit/<site>/spec/website_spec.json --out f22_audit/<site>/plan --generation-plan`

| site | pages kept | routes | resources | type | nav resolved / unresolved / external | forms | components | validation |
|---|---|---|---|---|---|---|---|---|
| python.org | 4/4 | `/`, `/community/`, `/jobs/`, `/psf-landing/` | **0** | `frontend_only` | 3 / 23 / 8 | 4 | 7 | valid, 0 errors, 0 warnings |
| mozilla.org | 4/4 | `/`, `/en-US/`, `/en-US/products/`, `/en-US/privacy/websites/cookie-settings/` | **0** | `frontend_only` | 3 / 15 / 34 | 6 | 2 | valid, 0 errors, 0 warnings |
| python.org (live) | 3/3 | `/`, `/jobs/`, `/psf-landing/` | **0** | `frontend_only` | 2 / 25 / 8 | 3 | 4 | valid, 0 errors, 0 warnings |
| mozilla.org (live) | 2/2 | `/en-US/`, `/en-US/privacy/websites/cookie-settings/` | **0** | `frontend_only` | 1 / 17 / 34 | 4 | 2 | valid, 0 errors, 0 warnings |

What this demonstrates:

* **Every inspected page survives.** Page ids and routes are an exact set-equality with the
  specification in all four artifacts (asserted, not eyeballed).
* **Routes remain correct.** No route is invented, renamed or merged; `/psf/` (linked but not
  crawled) stays an *unresolved* destination with a reason instead of becoming a page or a table.
* **Documentation pages are not turned into CRUD resources.** Zero resources for all four, because
  no data surface declares a write operation — even though python.org's plans contain four
  `GET /search/` forms and mozilla.org's contain six.
* **The Planner does not reject realistic specifications.** All four plans validate with zero
  issues and zero warnings; 116 / 137 / 93 / 73 explicit unknowns are recorded instead of guessed.
* **The prose contract could not have planned them.** Feeding the python.org description to
  `core.project_contract.validate_plan` substitutes a default resource — the behaviour Phase 4
  exists to prevent, and the reason `pipeline_readiness` says `ready: false` for all four today.

Artifacts: [python.org plan](f22_audit/python.org/plan/website_plan.md),
[mozilla.org plan](f22_audit/mozilla.org/plan/website_plan.md),
`website_plan.json` / `plan_validation.json` / `planner_input.json` beside each.

## 10. Existing Planner regression results

No file on the natural-language path was modified. Behaviour is pinned by tests:

* `"Build a simple todo app with a React frontend and a Django REST API"` → `full_stack`,
  `resource: todo`, `scaffold: crud`, `domain_planned: true`.
* `"Build a REST API for books with Django"` → `api_only`, frontend tasks dropped.
* `"Create a notes app with a React frontend"` → `frontend_only`, `scaffold: crud`.
* multi-resource shopping request → `product` + `order`, `full_stack`.
* `"A library app with books and authors"` with only a `book` resource → still rejected with
  `"does not cover entities named in the request: author"` (the lexical gate is intact for prose).
* an invalid `project_name` (`"Example Docs (reconstruction)"`) → still rejected.
* `classify_project_type` unchanged for four representative requests.

And the structured path is proven not to consult it: a test replaces
`core.project_contract.validate_plan` / `validate_resources` with raising mocks and the full
`adapt → to_generation_plan` path still succeeds.

## 11. Limitations that must be addressed in Phase 5

1. **The F20 shell is tab-per-resource, not route-driven.** A plan's `routes[]` have no renderer:
   the shell draws one tab per domain resource, so a page that owns no resource loses its route,
   and a plan with zero resources has nothing to draw. Recorded per plan as
   `capabilities.current_shell_support.supported: false` and reported by `pipeline_readiness`.
2. **The domain contract cannot express "no resources".** `contract_from_plan` requires at least
   one resource (`DomainContractError: resource '<empty>' must be a snake_case name`) and
   `core.domain.default_resources` will invent one. Phase 5 needs a zero-resource, multi-page
   frontend-only mode — the smallest change being a route-driven shell plus a domain contract that
   accepts an empty resource list when `project_type == "frontend_only"`.
3. **Phase 3 emits `entities: []`.** The entity bridge exists and is exercised by fixtures that
   declare entities, but no inference layer populates it from real pages. Until it does, a real
   dashboard reconstructs as `frontend_only`. This is correct-by-evidence, not a bug, and it is
   the one reason the "dashboard with real resources" case is proven on a declared-entity fixture
   rather than on python.org.
4. **Navigation coverage is the crawl's coverage.** python.org's footer contributes 23 unresolved
   in-site destinations, mozilla.org's 15; they are listed with reasons, never fetched. A faithful
   reconstruction needs either a larger crawl budget or a decision to render unresolved
   destinations as plain links.
5. **Page content is not extracted.** Sections carry role, heading, text length and link count —
   enough to plan structure, not enough to reproduce copy. Phase 5 needs a content layer.
6. **Forms are described, never exercised.** Submission, validation and error surfaces stay unknown
   by construction; a contact form reconstructs as a form with no behaviour.
7. **Assets are references only** (`assets.note`: no asset was downloaded), so a reconstruction
   that renders images must fetch them in a later phase.
8. **Dynamic routes are not modelled.** `/jobs/` is a page; a hypothetical `/jobs/{id}` has no
   representation. No fixture needed this, so nothing was invented for it.
9. **Project naming loses punctuation.** The existing name contract (`[A-Za-z0-9][A-Za-z0-9 _-]{0,79}`)
   turns "Welcome to Python.org" into "Welcome to Python org". Correct for the contract, worth
   revisiting when the plan owns its own naming.
10. **`pipeline_readiness` is advisory.** The CLI writes artifacts and exits 0 for a valid plan
    that is not ready; refusing to generate is a Phase 5 wiring step, not something this phase can
    enforce end to end.

None of these involve website code generation, which this phase deliberately does not implement.

## 12. Verdict

**READY for WebsiteSpec planning integration.**

The milestone's own criterion is met: real Phase 3 artifacts produce valid, faithful plans —
every inspected page preserved with its id and route, zero invented pages, zero invented resources,
zero lexical rejections — and the natural-language workflow is bit-for-bit unchanged (222 existing
tests pass, and a mock test proves the prose contract is never called from the structured path).

Website *generation* from these plans is not ready, by design and by requirement: the current shell
and domain contract cannot render a resource-free multi-page plan. That gap is measured, named, and
scoped to Phase 5 rather than papered over with an invented resource.
