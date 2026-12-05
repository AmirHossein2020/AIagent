# Full-Stack Website Reconstruction Audit

**Repository:** `C:\Users\Lenovo\tutorial\Python\Python_app\AIagent`
**Audit date:** 2026-11-20
**Mode:** Read-only architecture audit
**Branch:** `main`
**Deliverable:** this report only; no features implemented and no Git commit created.

## 1. Executive summary

The repository has two real but separate capabilities:

1. A **generic domain-CRUD generator** that turns a natural-language plan into a
   contract-driven Django REST Framework backend and a React/Vite CRUD frontend,
   with static validation, migrations, generated API tests, and a runtime smoke test.
2. A **website-inspired static frontend generator** that inspects a URL, builds a
   WebsiteSpec/WebsitePlan, writes an independent React site, builds it, and drives it
   in Chromium.

The second capability does **not** create a backend. Its WebsiteSpec deliberately emits
`entities: []`, and its plan therefore declares zero resources. The Dukadoll plan in this
workspace is `frontend_only`, has 8 inspected routes, 0 resources, 0 forms and 111 recorded
unknowns. The generated Dukadoll site is a 16-page static storefront with an in-memory bag.

The generic backend generator is genuinely contract-driven, but its contract vocabulary is
small: eight scalar types, FK/M2M relations, up to eight resources and sixteen fields each.
It generates CRUD viewsets and ModelSerializers, not domain services. It has no
authentication/permissions, no OneToOne, no image/file fields, no unique constraints or
other database constraints, no admin registration, no filtering/search/pagination, no
transactions or business rules, and no production serving/CORS configuration. It can make a
shopping-shaped CRUD API (products, categories, cart items, orders, order items), but it
cannot make a real ecommerce application without substantial new work.

**Bottom line:** the current system can generate a genuine Django backend only for the
narrow, evidence-backed CRUD contract it understands. It cannot yet generate a genuine
domain-specific full-stack website from an inspected reference. The correct first step is an
evidence-backed semantic/capability layer plus a backend specification contract, not a
larger prompt.

## 2. Verified current architecture

### 2.1 Repository and Git state

| Item | Finding |
|---|---|
| Branch | `main` |
| Working tree | **Extremely dirty** |
| Modified tracked files | 20 |
| Deleted tracked files | **11,673** |
| Untracked files | 130 |
| Deleted lines reported by Git | ~2,382,000 |

The deletions are overwhelmingly tracked generated projects under `output/`. At audit time
`output/` contains only a partial `Mallow` static site; previously tracked projects such as
`Deterministic Todo App`, `Foxglove Books`, `Shopping_Website` and others are absent from the
working tree though still readable from Git history. The earlier website work is also
uncommitted: `core/orchestrator.py`, `website_inspired/*`, `test_website_inspired.py`, plus
new untracked `core/website_request.py`, `website_plan`, `site_spec`, `site_inspection`,
`f23_audit/dukadoll.com` and the prior report.

This audit **did not restore, delete, rename or commit anything**. The dirty state is a real
risk to implementation: the current working tree is not a reproducible baseline and the
generated-artifact history cannot be inspected as live files.

There is no `README.md`, `AGENTS.md` or `CLAUDE.md` at the project root. Many phase reports
exist (`F21_WEBSITE_RECONSTRUCTION_PHASE1.md`, `SITE_INSPECTION_REPORT.md`,
`WEBSITE_SPEC_PHASE3.md`, `WEBSITE_PLAN_PHASE4.md`, `WEBSITE_INSPIRED_PHASE6.md`, and others).
They were treated as historical evidence only; implementation was checked directly.

### 2.2 Entry point

`main.py:13`:

```python
prompt = " ".join(sys.argv[1:]).strip() or input("Describe your project:\n\n")
```

`main.py:16` calls `Orchestrator.build_project(prompt)`. Interactive and command-line input
use exactly the same routing.

`core/orchestrator.py:411-416` performs URL detection first:

```python
website = parse_website_request(project_description)
if website is not None:
    return self.build_website(website)
```

A URL bypasses the generic Manager, Architect, domain contract, scaffolds and smoke tester.
Ordinary prose continues into `ManagerAgent.plan_project`, then `ArchitectureAgent.design`,
then the generic contract path.

### 2.3 A. Generic Django/React project generation

Verified flow:

```text
main.py
  -> Orchestrator.build_project
  -> ManagerAgent.plan_project                     LLM, validated by core.project_contract.validate_plan
  -> ArchitectureAgent.design                     LLM, metadata only
  -> bind_architecture(contract_from_plan(plan))  deterministic validation/binding
  -> ProjectWorkspace(project_name)                creates output/<name>
  -> PlannerAgent.create_blueprint                 deterministic file inventory/task list
  -> TemplateGeneratorAgent.generate_docs
  -> DomainTemplateGeneratorAgent.generate_backend (for backend resources)
  -> TemplateGeneratorAgent.generate_react
  -> DomainTemplateGeneratorAgent.generate_frontend (resources + full_stack + crud)
     or TemplateGeneratorAgent.generate_react_app (minimal/legacy path)
  -> ProjectValidatorAgent.validate                pip install, Django commands, npm build, conformance
  -> FixerAgent repairs (bounded)
  -> SmokeTester.run                               isolated servers and API/proxy checks
  -> cleanup of db.sqlite3/__pycache__
```

Important code points:

- `agents/manager.py:13-114` asks the model for resources/fields and retries rejected plans.
- `agents/architecture.py:9-41` asks only for app/page/component names, never source.
- `core/domain.py:236-420` validates the resource graph and binds architecture names.
- `core/project_contract.py:109-151` maps the planner response to a normalized plan, uses
  `default_resources` if no resources were returned, and flags `domain_planned: false`.
- `agents/planner.py:21-104` builds the blueprint and tasks. **It emits backend files but no
  backend generation tasks**; its task list is frontend-only (`frontend/src/appConfig.js` or
  `frontend/src/App.jsx`).
- `agents/domain_generator.py:96-120` writes the deterministic Django backend.
- `agents/domain_generator.py:591-703` writes the deterministic React domain frontend.
- `core/smoke.py:1028-1087` starts the generated Django and Vite servers and exercises APIs
  through the dev proxy.

The generic path has no browser UI test. Its runtime proof is HTTP/API and proxy proof; a
React render can still be blank while these pass.

### 2.4 B. API-only generation

Verified flow:

```text
plan -> project_type == "api_only"
  -> architecture backend_apps
  -> contract resources
  -> blueprint: backend files only, no frontend files
  -> DomainTemplateGeneratorAgent.generate_backend
  -> validator: requirements, Django check, makemigrations --check, migrate, Django tests
  -> final validation/conformance
  -> SmokeTester: Django server, API CRUD for every resource, FK/M2M relation checks
  -> no frontend/API proxy/browser checks
```

`agents/planner.py:27-49` removes the frontend blueprint for `api_only`.
`core/smoke.py:1030-1045` records frontend runtime as skipped.

### 2.5 C. Frontend-only generation

Verified flow:

```text
plan -> project_type == "frontend_only"
  -> contract may declare resources, but no backend is generated
  -> TemplateGeneratorAgent.generate_react (Vite infrastructure)
  -> DomainTemplateGeneratorAgent.generate_frontend only when full_stack+crud
     otherwise TemplateGeneratorAgent.generate_react_app
  -> frontend validation/build
  -> SmokeTester: Vite startup and index.html; API proxy skipped
```

For a frontend-only project with a CRUD resource, the legacy `generate_react_app` path keeps
hardcoded title/description/completed assumptions (`agents/template_generator.py:320-...`).
The domain multi-resource path is not used without a backend. This is a compatibility artifact,
not a general frontend domain generator.

### 2.6 D. URL-only reconstruction (Dukadoll)

Verified flow:

```text
parse_website_request("dukadoll.com")
  -> WebsiteRequest(url="https://dukadoll.com/")
  -> Orchestrator.build_website
  -> website_inspired.generate.load_plan(url, max_pages=8, max_depth=1, timeout=180)
       -> site_inspection.runner.inspect_site
       -> site_spec.build_spec
       -> website_plan.adapter.adapt
       -> website_plan.validator.validate_plan
  -> validate_plan -> write_plan_artifacts
  -> website_inspired.brief.build_brief / validate_brief / write_artifacts
  -> website_inspired.generate.generate_project
       -> TemplateGeneratorAgent.generate_react
       -> website_inspired.frontend.frontend_files
       -> FileWriterAgent
  -> install/build Vite
  -> website_inspired.verify.verify_project (Playwright)
```

`core/orchestrator.py:276-409` makes every stage explicit and returns `False` on failure.
There is no fallback to the generic Planner. This part is implemented and was previously
exercised interactively, but the current audit did not re-run it; the current plan artifacts
were inspected.

### 2.7 Shared components versus separate pipelines

| Component | Generic | URL reconstruction |
|---|---|---|
| `main.py` / `Orchestrator.build_project` | yes | yes |
| Planner/Architect/domain contract | yes | **no** |
| `ProjectWorkspace`, `FileWriterAgent` | yes | yes |
| React/Vite template infrastructure | yes | yes |
| Deterministic Django domain scaffold | yes | **no** |
| Website inspection/spec/plan | no | yes |
| `website_inspired` content/frontend | no | yes |
| Static validator/build/repair | yes | build only; no repair loop |
| Runtime API smoke | yes | **no** |
| Playwright browser verification | **no** | yes |

The shared pieces are file writing, React infrastructure and the top-level orchestrator. The
domain model, validation, runtime smoke and website understanding are separate.

## 3. Actual backend generation capabilities

### 3.1 What the deterministic generator actually supports

Source: `agents/domain_generator.py`, driven by `core/domain.py`.

| Capability | Status | Evidence / limitation |
|---|---|---|
| Django project/apps | Implemented | Copies `templates/django`; writes one app per resource. |
| Models | Implemented for declared fields | `_models_source`, `_model_field_lines`. |
| Scalar fields | Implemented: `str`, `text`, `int`, `float`, `decimal`, `bool`, `date`, `datetime` | `core/domain.py:23`. |
| FK and M2M | Implemented | `relation: fk/m2m`, target validation, reverse serializer fields. |
| OneToOne | **Missing** | `RELATIONS = {"", "fk", "m2m"}`; `core/smoke.py` can read a OneToOne but the contract/generator cannot emit one. |
| Serializers | Implemented basic ModelSerializer plus read-only reverse nesting | `domain_generator.py:316-342`. |
| Views/viewsets | Implemented generic `ModelViewSet` | `domain_generator.py:344-355`; no custom actions, services or permissions. |
| Routers/URLs | Implemented `DefaultRouter` at `/api/<plural>/` | `domain_generator.py:357-366`. |
| Validation | DRF/serializer field validation only | No domain validators, no cross-field rules, no state machines. |
| Migrations | Initial migration generated in code | `_migration_source`; validator checks `makemigrations --check` and applies it. |
| Database | SQLite only | `DATABASES = ...sqlite3`; no env-driven production database. |
| Admin | URL exists, **models are not registered** | `config/urls.py` has `admin/`; no `admin.site.register` in `agents`, `core` or templates. |
| Pagination | Disabled | `REST_FRAMEWORK = {"DEFAULT_PAGINATION_CLASS": None}`. |
| Filtering/search/ordering | **Missing** | No `filterset_fields`, `search_fields`, `ordering_fields`. |
| Authentication | **Missing** | No auth classes, token/session flow or user ownership. Django auth is installed, unused by APIs. |
| Permissions | **Missing** | No `permission_classes`; every viewset is open. |
| File/image uploads | **Missing** | No `ImageField`/`FileField`, `MEDIA_ROOT`, parser config or multipart frontend. |
| Unique/index/constraints | **Missing** | No `unique=True`, `unique_together`, indexes or checks. |
| Transactions | **Missing** | No `transaction.atomic`; no multi-row operations. |
| Business logic | **Missing** | Viewsets only; no totals, stock decrement, checkout, state transitions or services. |
| Nested writes | **Missing** | Reverse relations are read-only nested representations. |
| Generated backend tests | Partial | One CRUD roundtrip, required-field rejection, FK invalid reference, 404 (`domain_generator.py:526-590`). |
| Runtime integration | Implemented for CRUD | `core/smoke.py` starts isolated Django/Vite, tests every resource/relation. |
| Browser UI test | **Missing** | Smoke checks HTTP and proxy, not rendered React interactions. |

### 3.2 Hardcoded scaffold assumptions and dead/legacy paths

1. **`agents/template_generator.py:35-242`** is a legacy deterministic Todo scaffold:
   `title`, `description`, `completed`. It is still reachable for some minimal/frontend-only
   paths and is the historical source of the fixed scaffold.
2. **`agents/template_generator.py:250-260`** keeps the minimal React page when `crud=False`;
   the frontend is then not domain-specific.
3. **`agents/backend_generator.py:12-28`** still states “Define only the requested Django model
   (title, description, completed, created_at)” for every `models.py`, and forbids auth/CORS/
   User. This contradicts the contract-driven generator. It is present, instantiated by the
   orchestrator, but **not scheduled**: `PlannerAgent.create_blueprint` emits no backend tasks,
   and the generation loop only receives frontend tasks. It is therefore legacy/unused in
   normal domain generation.
4. **`agents/validator.py:12`** `REQUIRED_FIELDS = ("id", "title", "description", "completed",
   "created_at")` and lines 350-352 hardcode the same frontend payload checks. These are used
   by the legacy single-resource contract path, not the multi-resource `validate_contract_domain`
   path.
5. **`core/domain.py:31-38`** forbids authentication, payments, dashboards and similar features
   unless the request literally contains the feature word. This is useful scope control but
   also blocks essential ecommerce capabilities unless the planner/user explicitly asks for
   them.
6. **`core/registry.py`** defines an unused `AgentRegistry` with `BackendAgent` and
   `ReviewerAgent`; no production import uses it.

### 3.3 Can this backend support a real ecommerce application?

**Not as-is.** It can generate a shopping-shaped schema:

- category, product, cart_item, order, order_item;
- FK/M2M relationships;
- decimal prices and integer quantities;
- generic CRUD endpoints;
- basic API tests and runtime CRUD checks.

It cannot generate:

- users/ownership or authenticated carts/orders;
- image/file uploads or product media;
- inventory reservation and atomic stock decrement;
- order totals calculated server-side;
- checkout, payment, refunds or idempotency;
- discounts, shipping or tax rules;
- admin operations over catalogue/orders;
- filtered/paginated catalogue APIs;
- unique constraints (e.g. one cart line per product);
- transactional checkout and oversell prevention;
- production database/CORS/security configuration.

The existing `test_domain.py` shopping fixture confirms the first group, not the second.
`SHOPPING` is five resources and a few fields; it is a CRUD fixture, not an ecommerce
specification.

**Verdict:** implemented for contract-shaped CRUD; **partial** for domain-shaped CRUD;
**missing** for operational full-stack domain applications.

## 4. Frontend/backend integration assessment

### 4.1 What exists

- The backend and frontend are both generated from the same `DomainContract`, so resource
  names, field names and `/api/<plural>/` paths are aligned by construction.
- `agents/domain_generator.py:704-789` writes `src/api.js` with `API_BASE`
  (`VITE_API_BASE ?? "/api"`), fetch, JSON Content-Type, error parsing, `fieldErrors`, and
  PATCH/DELETE helpers.
- `agents/frontend_runtime.py:105-180` implements `useResources`, loading state, per-resource
  errors, server-order reconciliation and mutations.
- `agents/domain_generator.py:669-703` writes a Vite config with a `/api` proxy for both
  `server` and `preview`; `VITE_API_PROXY_TARGET` can override the backend port.
- `core/smoke.py:816-854` tests the list/create/delete path through the Vite proxy.
- `agents/domain_validator.py:224-320` and `core/smoke.py:857-900` compare generated source
  against the plan contract.

### 4.2 What is missing or unreliable

| Area | Status | Detail |
|---|---|---|
| Canonical API contract artifact | Missing | There is no OpenAPI/JSON Schema/generated contract file. Backend and frontend source are generated twice from the same Python contract; conformance is checked by string/source inspection, not a shared schema. |
| Auth token handling | Missing | No login endpoint, token storage, Authorization header or session flow. |
| User ownership | Missing | No `owner` field, `request.user` filtering or per-user querysets. |
| CORS | Missing | No `django-cors-headers`; only the Vite dev/preview proxy works. |
| Production integration | Missing | No static frontend serving, reverse proxy, gunicorn, WhiteNoise or deployment config; `vite preview` is a development preview. |
| Environment configuration | Partial | `VITE_API_BASE` and `VITE_API_PROXY_TARGET`; Django `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, database are hardcoded development values. |
| API versioning | Missing | Fixed `/api/` prefix. |
| Error format contract | Partial | DRF field errors and `detail` are handled; no standardized error envelope or error codes. |
| Pagination/filter/search | Missing | Disabled server-side; frontend lists all records. |
| File upload | Missing | JSON-only fetch; no multipart parser or media URL. |
| Loading/empty/error states | Partial | Domain CRUD has loading/error status; website static UI has its own states. |
| Frontend/backend startup | Development only | Smoke starts both with temporary SQLite and Vite proxy. No production startup. |
| Frontend contract independence | Risk | Frontend helpers are generated from the same in-memory contract, but because the artifact is not versioned/serialized, a future generator can silently drift. |

**Conclusion:** integration is adequate for a generated CRUD prototype in development. It is
not a reliable contract boundary for independently generated full-stack software.

## 5. Website reconstruction assessment

### 5.1 What inspection provides

`site_inspection` is a serious, security-conscious crawler:

- URL canonicalization and public-address guard (`site_inspection/urls.py`,
  `site_inspection/guard.py`): rejects credentials, unsupported schemes, private/loopback/
  metadata addresses, validates every redirect hop, blocks cross-origin subresources.
- robots.txt handling with RFC 9309 semantics (`site_inspection/robots.py`).
- Page budget/depth/deadline limits (`site_inspection/limits.py`), bounded crawl.
- DOM extraction of pages, routes, sections, headings, navigation, forms/controls, tables,
  lists, assets, computed design tokens and interaction counts.
- Artifacts and screenshots (`f23_audit/dukadoll.com/inspection`).

### 5.2 What the WebsiteSpec contains

`site_spec/builder.py` builds:

- identity (title, description, language, origin, favicon, social metadata);
- pages, route tree, parent relationships;
- information architecture and navigation (primary/footer, unresolved/external);
- components (shared nav/header/footer/sections);
- design tokens (palette, type, radii, breakpoints, dark mode);
- assets as references only, never downloaded;
- forms with method/action/controls/required/options;
- interactions observed counts;
- analysis: duplicates, conflicts, shared regions, coverage;
- gaps/unknowns and provenance.

But at `site_spec/builder.py:734-735`:

```python
"entities": [],
"entities_note": "entity inference requires the Phase 4 analyst; this specification deliberately declares none",
```

No page is converted into a data entity. `website_plan/adapter.py:337-363` can convert
entities if they exist, but the spec never populates them. `website_plan/planner.py:215-248`
explicitly says a resource-free plan is the honest Phase 4 result for a documentation site
and cannot be handed to the old domain-shell pipeline.

### 5.3 Dukadoll evidence

Current artifacts:

- `f23_audit/dukadoll.com/spec/website_spec.json`
- `f23_audit/dukadoll.com/website_plan.json`
- `f23_audit/dukadoll.com/website_brief.json`
- `f23_audit/dukadoll.com/verification.json`
- `f23_audit/dukadoll.com/screenshots/`

Verified values from the current plan:

| Field | Value |
|---|---|
| Project type | `frontend_only` |
| Resources | `[]` |
| Resource count | 0 |
| Pages | 8 (`/`, `/blog`, `/customize`, `/duka-game`, `/products/doll-bedding`, `/products/doll-clothes`, `/products/dolls`, `/ready-boxes`) |
| Forms in plan | 0 |
| Unknowns | 111 |
| `requires_data_backend` | false |
| `unmapped_entities` | empty (there were no entities to reject) |

The prior generated Dukadoll application is a static storefront with 16 authored pages,
catalogue search/filter/sort, product detail pages, collections and a client-side bag. The
bag is explicitly in-memory (`website_inspired/frontend.py:79-86`), and the generator’s
`check_project` rejects any `fetch()`/XHR in generated source
(`website_inspired/generate.py:303-309`): **the website generator is designed not to use an
API.**

### 5.4 What is available to a future backend architect

Available:

- observed routes and page roles;
- headings, sections, labels, navigation labels;
- forms and controls with names/labels/types/required/options/action/method;
- listing/table/list shapes and item counts;
- interaction counts and explicit unobserved behaviours;
- design tokens and asset references;
- gaps, limits and provenance/confidence.

Missing:

- entity identity (product, order, customer, article, etc.);
- field semantics and types for each entity;
- write/read ownership and permissions;
- workflow transitions and invariants (cart→checkout→order, stock decrement);
- request/response contracts for observed forms;
- authentication/account requirements;
- business rules (tax, shipping, totals, discounts);
- server-side validation/error behavior;
- hidden/admin capabilities;
- which observed UI is decorative versus backed by data.

The forms are recorded but **not submitted**; the spec explicitly lists validation, client
state, sorting/filtering/search/pagination and authenticated areas as unobserved
(`site_spec/builder.py:294-303`). A backend architect cannot safely infer them.

### 5.5 Category detection

`website_inspired/brief.py` classifies from evidence with weighted lexical and structural
signals. The Dukadoll classification is ecommerce (0.74) from product routes, collection
sections and a builder route. This is useful for choosing **presentation** and content
pools. It is not a data-model inference and does not create resources.

### 5.6 Verification

`website_inspired/verify.py:1093-1126` drives Chromium against the built static site and
checks routes, layout, catalogue search/filter/sort, bag quantity/clear, product detail,
articles/docs, FAQ, contact/newsletter, mobile menu, tablet, identity, internal links,
independence and console errors. It proves the static site is visually operational.

It does **not** check a Django server, API, database, auth, persistence or checkout, because
none exists in this pipeline.

## 6. Verified limitations and technical debt

| Finding | Path / function | Evidence | Status | Recommended action |
|---|---|---|---|---|
| WebsiteSpec never infers entities | `site_spec/builder.py:734` | hardcoded `entities: []`; plan has 0 resources; note names missing analyst | Missing | Build a semantic/entity phase; keep empty as valid only for static sites. |
| WebsitePlan has no backend requirements | `website_plan/adapter.py:337-383` | resources only from entities; Dukadoll frontend_only | Missing | Add explicit `backend_requirements`/capability inventory, not automatic resource invention. |
| Website pipeline ignores domain contract/backend generator | `core/orchestrator.py:276-409` | `generate_project` only writes static React | Missing | Add a gated full-stack branch; keep static default. |
| Website generator forbids network clients | `website_inspired/generate.py:303-309` | rejects `fetch`/XHR | Intentional for static mode | Permit API client only in a full-stack mode with an approved contract. |
| Dukadoll bag is in-memory | `website_inspired/frontend.py:79-86` | `useState`; no fetch | Partial | Add Cart/CartItem persistence when backend mode is enabled. |
| Generic backend has no auth/ownership | `agents/domain_generator.py:344-355`; `templates/django/config/settings.py` | generic ModelViewSet; no permission classes | Missing | Add auth contract and generated permission/ownership layer. |
| Generic backend has no admin models | `agents/domain_generator.py:122-176`; no `admin.site.register` | admin URL only | Missing | Generate `admin.py` registrations from contract. |
| Generic backend only SQLite/development settings | `agents/domain_generator.py:165-173` | hardcoded DEBUG/SECRET/database | Partial | Environment-driven settings and production profile. |
| Generic backend no filtering/pagination | `agents/domain_generator.py:173`; no filter config | `DEFAULT_PAGINATION_CLASS: None` | Missing | Add contract fields and API query semantics. |
| Limited field/relationship vocabulary | `core/domain.py:23-27` | 8 scalars; fk/m2m only | Partial | Extend versioned schema with image/file, email, URL, UUID, one-to-one, constraints. |
| Legacy Todo prompts/validators | `agents/template_generator.py:35-242`; `agents/backend_generator.py:21`; `agents/validator.py:12,350` | hardcoded `title/description/completed` | Debt | Isolate/deprecate behind explicit legacy path. |
| Backend LLM generator not scheduled | `agents/planner.py:35-103`; `core/orchestrator.py:484-...` | no backend tasks; loop consumes tasks | Unused | Remove from production path or reintroduce with a backend contract. |
| No canonical API artifact | `agents/domain_generator.py:704-789`; `core/smoke.py` | two source generators, source-string conformance | Missing | Generate a versioned OpenAPI/JSON Schema contract first. |
| No production frontend/backend serving | `templates/react/vite.config.js`; `templates/django/config/settings.py` | Vite proxy only; no CORS/static/gunicorn | Missing | Add production template and documented topology. |
| Generic UI not browser-tested | `core/smoke.py:816-854` | HTTP/proxy checks only | Partial | Add Playwright E2E for generated CRUD, then full-stack workflows. |
| Existing working tree is not clean | Git state | 11,673 deleted tracked files, 20 modified, 130 untracked | Risk | Establish a baseline/commit policy before implementation; do not silently regenerate over it. |
| Large historical reports can mislead | root `*.md`, `audit/` | reports conflict with current code (e.g., old failure catalog) | Debt | Treat code/tests as authority; add a current architecture doc after approval. |

## 7. Ecommerce case study: minimum complete Django backend

This is a design, not an implementation. It is based on the Dukadoll UI (catalogue, product
detail, collection pages, bag) and the current generic backend limits.

### 7.1 Essential domain model

| Model | Key fields | Relationships / constraints |
|---|---|---|
| `Category` | name, slug (unique), description, active | Product FK or M2M depending on catalogue model |
| `Collection` | name, slug (unique), description, active | M2M `Product` through ordering if curation order matters |
| `Product` | name, slug (unique), description, price `Decimal`, currency, active, `inventory_quantity` (or separate Inventory), created/updated | FK Category; M2M Collection; images reverse |
| `ProductImage` | image, alt, position | FK Product; unique `(product, position)`; media storage |
| `Address` | label, recipient, line1, line2, city, region, postal_code, country, phone | FK User; default-address rule |
| `Cart` | status (`active`, `converted`, `abandoned`), currency, guest_token, timestamps | FK User nullable; unique active cart per user/guest; totals derived |
| `CartItem` | quantity, unit_price snapshot, timestamps | FK Cart, FK Product; unique `(cart, product)`; quantity > 0 |
| `Order` | number (unique), status, currency, subtotal, shipping, tax, total, email, timestamps | FK User, FK Address snapshot; totals server-calculated; status transition rules |
| `OrderItem` | product_name, sku, quantity, unit_price, line_total | FK Order, FK Product nullable `PROTECT`/snapshot; immutable after order |
| `Payment` | provider, provider_reference, amount, currency, status, idempotency_key, timestamps | OneToOne/FK Order; unique provider reference/idempotency; never trust browser amount |
| `Discount` (optional but often essential for a store) | code, kind, value, active window, usage limit | Unique code; order-level application; validation rules |

Use Django's built-in `User` (or a custom user only if required) for authentication. Do not
put a password or token in a generated React bundle.

### 7.2 Essential relationships and rules

- `Product.category` → FK, `PROTECT` (or explicit uncategorised state).
- `Product.collections` → M2M with optional through model for order.
- `Cart.user` → FK nullable; guest carts use an opaque signed cookie/session token, never a
  user-supplied id.
- `CartItem` unique per `(cart, product)`, quantity positive, price snapshot captured when
  added.
- `Order` belongs to exactly one user/guest checkout identity; addresses are snapshotted so
  later address edits do not alter historical orders.
- `OrderItem` snapshots product name, SKU, unit price and quantity; deleting a product must
  not delete order history.
- Checkout is one database transaction: revalidate stock, create order/items, decrement
  inventory with row locks/atomic update, create payment intent, clear/convert cart.
- Server computes subtotal/tax/shipping/total from trusted data; the client may display but
  never submit authoritative totals.
- Inventory cannot go negative; concurrent checkouts must not oversell.
- Idempotency key prevents duplicate orders/payments on retry.
- Payment webhooks are authenticated and idempotent; order status changes only on verified
  provider events.
- Permissions: public read for active products/collections; authenticated owner-only carts,
  addresses and orders; staff-only catalogue/order admin; no client-supplied ownership.

### 7.3 Minimum API surface

```text
GET    /api/categories/
GET    /api/categories/{slug}/
GET    /api/collections/
GET    /api/collections/{slug}/
GET    /api/products/?category=&collection=&search=&ordering=&page=
GET    /api/products/{slug}/

GET    /api/cart/                     current user/guest cart
POST   /api/cart/items/               {product_id, quantity}
PATCH  /api/cart/items/{id}/          {quantity}
DELETE /api/cart/items/{id}/

POST   /api/auth/register/
POST   /api/auth/login/               session or token
POST   /api/auth/logout/
GET    /api/auth/me/

GET    /api/addresses/
POST   /api/addresses/
PATCH  /api/addresses/{id}/
DELETE /api/addresses/{id}/

POST   /api/checkout/                 server-priced order + payment intent
GET    /api/orders/                   own orders
GET    /api/orders/{number}/          own order
POST   /api/payments/webhook/         provider-authenticated, idempotent

# staff/admin
GET/POST/PATCH /api/admin/products/...
GET/PATCH      /api/admin/orders/...
```

The current generic router provides only the resource CRUD subset. Cart/checkout/payment
actions, ownership filtering, nested lines, query filtering and admin operations are new
components.

### 7.4 Essential versus optional

**Essential for a real storefront**

- catalogue and collection reads;
- product detail and images;
- authenticated user accounts (or a deliberate guest-checkout design);
- persistent cart;
- addresses;
- orders and order items with immutable price snapshots;
- server-side totals and inventory validation;
- a payment integration or an explicitly mocked payment boundary;
- staff admin for products/inventory/orders;
- authorization and ownership checks;
- database constraints/transactions and tests.

**Strongly inferred from the reference UI, but not observed as backend behavior**

- add-to-bag writes;
- collection/category filtering;
- stock availability and price authority;
- checkout entry point.

**Optional / later**

- discounts and promotions;
- reviews/ratings;
- wishlists;
- multiple currencies/tax engines;
- shipping-rate integrations;
- returns/refunds;
- recommendation engine;
- email marketing;
- guest account merging;
- advanced CMS.

**Unknown / must not be invented**

- the reference's actual payment provider, tax rules, shipping policy, inventory system,
  account model, order lifecycle, admin capabilities or hidden endpoints.

## 8. Proposed target architecture

### 8.1 Pipeline

| # | Stage | Deterministic or LLM | Output / gate |
|---|---|---|---|
| 1 | URL detection and secure inspection | Deterministic | Validated public URL, robots/limits, evidence bundle. Reuse `site_inspection`. |
| 2 | WebsiteSpec generation | Deterministic | Versioned evidence graph; no invented entities. |
| 3 | Capability analysis | LLM proposes, deterministic validates | Observed/inferred/essential/unknown inventory with evidence IDs. |
| 4 | Business domain analysis | LLM proposes, deterministic validates | Candidate entities, roles, workflows, invariants; every claim linked to evidence or marked product requirement. |
| 5 | Data model and relationship design | LLM proposes, deterministic compiler validates | `BackendSpec`: models, fields, relations, constraints, ownership, lifecycle. |
| 6 | Backend architecture specification | Deterministic | Apps, services, endpoints, auth policy, admin, settings, migration plan. |
| 7 | API contract generation | Deterministic | Versioned OpenAPI/JSON Schema; single source of truth. |
| 8 | Backend generation | Deterministic templates + constrained LLM services | Django source, migrations, tests, admin, settings. |
| 9 | Frontend generation | Deterministic design + constrained LLM copy | React pages/components driven by the API contract. |
| 10 | API contract validation | Deterministic | Schema/route/field/auth parity; no frontend-invented calls. |
| 11 | Integration | Deterministic | Env/proxy/CORS/session/startup; production topology. |
| 12 | Database migration and validation | Deterministic | `check`, `makemigrations --check`, `migrate`, constraints. |
| 13 | Unit/integration testing | Deterministic | Model/service/API/contract tests; auth and ownership. |
| 14 | End-to-end browser testing | Deterministic | Real UI→API→DB workflows; desktop/tablet/mobile. |
| 15 | Focused repair and readiness | Deterministic policy; bounded LLM repair | Fail closed; no silent scaffold fallback; readiness report. |

### 8.2 Evidence classes

Every capability must carry one of:

- **Observed:** directly seen in inspection (route, control, form action/method, label,
  listing shape), with evidence and confidence.
- **Strongly inferred:** structural/UX evidence plus product conventions, with rationale and
  confidence; never presented as observed.
- **Essential product requirement:** necessary for the requested product to function even if
  the reference did not expose it (e.g. server-side totals, authorization, stock integrity).
  This must be explicit in the plan and approved as a new requirement.
- **Unknown/unsupported:** recorded and not implemented; UI must say so or omit the workflow.

The backend architect may consume **observed** and **approved essential** items. It may
consume **strongly inferred** items only with an explicit assumption record and a schema
validation. It must never infer hidden endpoints or admin capabilities.

### 8.3 Contract-first design

Introduce a versioned `BackendSpec`/`FullStackPlan` above code generation:

```text
WebsiteSpec (evidence)
  -> CapabilityInventory
  -> BackendSpec:
       resources[] (name, fields, types, constraints, ownership)
       relations[]
       workflows[] (states, transitions, invariants, idempotency)
       roles/permissions[]
       endpoints[] (method, path, auth, request/response schema)
       admin surfaces[]
       seed/fixtures[]
  -> OpenAPI/JSON Schema
  -> Django generator
  -> React generator
  -> tests generated from the same schema
```

The contract must be serialized and checked into the audit artifact set. Both generators
must consume the serialized contract, not two independent in-memory interpretations.

### 8.4 LLM versus deterministic boundaries

**Use LLM reasoning for:**

- interpreting page semantics, grouping products/articles/accounts;
- proposing business capabilities and data entities;
- proposing model fields and workflow states;
- writing original copy, labels and content;
- proposing bounded repairs when a test identifies a semantic defect.

**Use deterministic Python for:**

- URL/SSRF/robots/limits and crawl policy;
- DOM evidence extraction and stable IDs;
- schema validation, naming, relation/cycle checks;
- contract compilation, API path generation, migration generation;
- source generation from approved templates;
- dependency installation, builds, migrations, tests, browser tests;
- ownership/auth policy enforcement and readiness gates;
- deciding whether a proposed entity has enough evidence to exist.

Never let the LLM write arbitrary files directly. It proposes structured data; deterministic
code renders and validates it. This preserves the existing successful pattern.

## 9. Component reuse and required new components

### Reuse without replacement

- `site_inspection/*`: URL guard, robots, crawler, extraction, limits, artifacts.
- `site_spec/builder.py`: pages, IA, components, design, forms, assets, gaps, provenance.
- `website_plan/adapter.py` and `website_plan/validator.py`: route preservation, entity bridge
  skeleton, evidence validation.
- `website_inspired/brief.py`, `content.py`, `frontend.py`, `verify.py`: category-aware
  design, original copy, responsive frontend and Playwright evidence.
- `core/domain.py`, `agents/domain_generator.py`, `agents/domain_validator.py`: contract
  validation, deterministic scaffold, conformance style; **extend**, do not replace.
- `core/project_workspace.py`, `agents/file_writer.py`: workspace and path safety.
- `core/smoke.py`: isolated Django/Vite startup, CRUD/relation/proxy checks; extend for
  contract artifacts and workflows.
- `agents/validator.py`: build/check/migrate/test orchestration.
- `core/orchestrator.py` repair loop: bounded, snapshot/restore, fail-closed.
- Existing test suites: domain, scaffold, website spec/plan/generation, F20 shell.

### New components

1. **`site_semantic` / capability analyst**: evidence-linked entity/workflow extraction;
   deterministic evidence validator.
2. **`backend_spec` schema and validator**: resources, field vocabulary, constraints,
   ownership, lifecycle, permissions, admin, API contract.
3. **`api_contract` generator/serializer**: OpenAPI/JSON Schema; single source for both
   generators and tests.
4. **Full-stack plan/versioning**: explicit `static` vs `full_stack` mode, user approval,
   and preservation of the current static default.
5. **Expanded Django generator**: auth, permissions, services/transactions, constraints,
   images/media, admin, filtering/pagination/search, environment settings, production config.
6. **Ecommerce reference implementation/templates**: Product/Category/Collection/Image,
   Cart/CartItem, Order/OrderItem, Address, Payment boundary; not hardcoded to Dukadoll.
7. **Frontend data/auth layer**: contract-driven client, session/token handling, persistent
   cart, checkout/order states, form validation and server errors.
8. **Full-stack verification**: contract tests, auth/ownership tests, two-user isolation,
   inventory concurrency, Playwright cart→checkout→order, admin smoke.
9. **Repair policy extension**: semantic repairs must target a contract assertion; no
   acceptance of unverified model-created files.
10. **Readiness report**: separates “builds”, “runs”, “workflow verified”, “unknowns”.

Do **not** replace the inspection/spec engines or the generic CRUD pipeline wholesale. The
existing pipeline is working within its stated scope and its tests encode hard-won behavior.

## 10. Migration and compatibility strategy

1. **Freeze and baseline first.** The working tree has 11,673 tracked deletions and
   uncommitted website changes. Before implementation, restore a known baseline or create an
   explicit preservation commit/branch with user approval. Do not let a new generator write
   over the existing `output/` history.
2. **Additive plan versions.** Keep current `plan_version` semantics; add a new
   `fullstack_plan_version` or version 2 only when the semantic/backend fields are present.
3. **Preserve static reconstruction.** If no entity/write evidence and no explicit user
   request for a backend, keep the current static path and its 59-check verifier. A
   reconstruction must not silently invent a backend.
4. **Feature-gate full-stack.** Require an explicit mode (for example an explicit
   `full_stack: true` instruction or an approved capability plan) before generating a
   backend. The default URL alone remains static unless evidence and the product contract
   justify otherwise.
5. **Extend, don’t mutate, the generic contract.** Introduce a versioned BackendSpec and
   adapt it to the existing `DomainContract` subset where possible. Keep current 8 scalar/
   fk/m2m fixtures passing. Add new field/relation types behind version checks.
6. **Keep API-only/frontend-only behavior unchanged.** New schema fields must be optional or
   have defaults; no generic path should require auth or a backend it did not request.
7. **Preserve generated projects and artifacts.** Generate into versioned directories; do
   not overwrite existing outputs without an explicit flag. Keep audit artifacts immutable.
8. **Serialize contracts before code.** Add contract artifacts and contract tests before
   changing the Django/React generators, so drift is visible.
9. **Incremental test gates.** Each phase must have fixtures that fail before the phase and
   pass after it; do not rely on a single end-to-end run.
10. **Deprecate legacy Todo paths explicitly.** `TemplateGeneratorAgent.generate`,
    `BackendGeneratorAgent` and the hardcoded validator fields should be isolated with
    migration tests; leave them until backward compatibility is proven, then remove.

## 11. Testing and acceptance criteria

### 11.1 What current verification proves

| Layer | What is checked | What it proves | What it does not prove |
|---|---|---|---|
| Generated backend tests | CRUD create/list/retrieve/update/delete, required fields, FK 400, 404 | Basic serializer/model behavior | Auth, ownership, business rules, concurrency, admin |
| `ProjectValidatorAgent` | pip install, Django check, migrations check/migrate, Django test, npm build, source conformance | Backend imports/migrates and frontend compiles; planned fields exist | UI renders or workflows work |
| `SmokeTester` generic | Isolated SQLite Django + Vite, API list/create/retrieve/update/delete, invalid input, FK/M2M, proxy | Generated CRUD API runs and dev proxy reaches it | Browser interaction, production config, auth |
| `website_inspired.verify` | 59 checks across static routes, layout, catalogue, bag, article/docs, FAQ, contact, responsive, console/network | Static site is visually and interactively operational | API, persistence, checkout, auth, database |
| Existing unit suites | Contract validation, scaffold, F20 shell, site inspection/spec/plan, website generation/verification | Implementation units behave as specified in those files | Current dirty tree passes; this audit ran no tests |

**This audit did not execute any test suite.** The table describes source-inspected test
coverage, not a fresh pass result. Existing audit reports were not used as proof.

### 11.2 Acceptance gates for the target system

1. **Semantic gate:** every entity/workflow has evidence or an explicit approved product
   requirement; unsupported items remain `unknown`.
2. **Contract gate:** BackendSpec and OpenAPI schema validate; no endpoint/field exists only
   in frontend or only in backend.
3. **Django gate:** `manage.py check`, `makemigrations --check --dry-run`, `migrate`, and
   generated unit tests pass on a clean database.
4. **Authorization gate:** anonymous, user A, user B and staff requests produce the intended
   401/403/owner-scoped results; two-user isolation is tested.
5. **Business-rule gate:** totals, stock, unique cart lines, state transitions, idempotency
   and transaction rollback are tested.
6. **Integration gate:** production-like API base/CORS/session configuration works; no dev
   proxy-only assumption is required for acceptance.
7. **Browser gate:** Playwright drives catalogue → cart → auth → checkout → order, plus
   failure/empty/loading states, desktop/tablet/mobile; console and network are clean.
8. **Independence gate:** no reference request, no iframe, no copied proprietary assets,
   branding or hidden backend behavior.
9. **Readiness gate:** report separates compiled, migrated, tested, browser-verified and
   unverified; no claim of “READY” when core workflows are untested.

## 12. Risks, dependencies and unresolved questions

### Risks

- **Working-tree integrity:** 11,673 deletions and uncommitted changes make implementation
  and rollback unsafe until a baseline is established.
- **Evidence hallucination:** an LLM can invent entities or business rules. The schema and
  evidence validator must reject unsupported claims.
- **Auth/security:** generated auth and payment code is security-critical; templates must be
  reviewed and tested, not merely generated.
- **Payment scope:** real payment integration requires provider selection, webhook security,
  PCI considerations and credentials; it should be a separate approved phase.
- **Reference legality/ethics:** respect robots, terms and copyright; do not copy source,
  private APIs, proprietary copy or assets.
- **Schema amplification:** adding many field types/relations increases generator
  combinations and test burden; use versioned, fixture-driven support.
- **Database choice:** SQLite is fine for generated demos/tests, not production ecommerce
  concurrency; production DB and migrations need explicit design.
- **Existing tests may encode legacy assumptions** (Todo fields, resource tabs) that conflict
  with full-stack page routes; migrate them deliberately.
- **Disk/environment:** prior runs had disk exhaustion and deleted outputs; keep generated
  artifacts outside the source tree or under managed retention.

### Dependencies

- A chosen auth strategy (Django session vs DRF token/JWT) and whether guest checkout is
  supported.
- A payment provider or an explicit mock boundary for the first phase.
- A production database/deployment target if “operational” includes deployment.
- Approval to restore/establish a clean Git baseline.
- Agreement on the essential ecommerce scope (images, inventory, discounts, shipping, tax).

### Unresolved questions

1. Should a URL alone ever be allowed to create a backend, or must full-stack mode be an
   explicit user choice?
2. What is the minimum real payment boundary for acceptance: a provider sandbox, or a
   deterministic fake payment service?
3. Are user accounts required, or is guest checkout plus order lookup sufficient?
4. Which image storage is acceptable for generated projects (local media, object storage)?
5. Which production database and serving topology are in scope?
6. Should existing legacy Todo scaffolds be removed or kept for compatibility?
7. How should unknown reference behavior be surfaced in the generated UI?

## 13. Recommended implementation roadmap

Each phase is independently testable and should stop for approval.

### Phase A — Baseline and audit artifacts

- Establish a clean, agreed Git baseline without destroying user changes.
- Add/retain this audit and current artifact inventory.
- Acceptance: reproducible branch, no untracked ambiguity, existing static/generic checks
  recorded from a clean run.

### Phase B — Evidence-backed capability layer

- Add semantic analysis over WebsiteSpec (no code generation).
- Emit entity/workflow/capability candidates with observed/strongly-inferred/essential/unknown
  labels and evidence IDs.
- Deterministic validator rejects unsupported entities and silent promotion.
- Acceptance: Dukadoll produces an evidence report that identifies catalogue/product/cart
  candidates **without** claiming checkout/payment/auth; static plans remain unchanged.

### Phase C — BackendSpec and API contract

- Define versioned schema for resources, fields, constraints, ownership, workflows, roles,
  endpoints, admin and seed data.
- Compile to OpenAPI/JSON Schema and validate.
- Acceptance: fixtures for catalogue, cart, order, auth and two-user ownership; no generator
  changes yet.

### Phase D — Django ecommerce generator

- Extend the deterministic generator for auth/ownership, images, constraints, services,
  transactions, admin, filtering/pagination/search, environment settings.
- Generate model/service/API tests and isolated smoke tests.
- Acceptance: clean database migrations, auth/owner tests, cart/order/inventory tests,
  two-user isolation.

### Phase E — Frontend integration

- Generate contract-driven API client/auth/session, persistent cart, checkout/order screens,
  errors/loading/empty states; retain the Dukadoll visual system.
- Acceptance: API contract parity test and component/build checks.

### Phase F — Full-stack browser E2E and repair

- Add Playwright catalogue→cart→auth→checkout→order, stock failure, unauthorized access and
  mobile/tablet.
- Add bounded repair targeting contract assertions.
- Acceptance: all gates in §11.2 pass; readiness report is honest about mocks/unknowns.

### Phase G — Compatibility and cleanup

- Run generic, API-only, frontend-only, static website suites.
- Deprecate legacy Todo-only paths.
- Acceptance: no regressions; generated artifacts and contracts are versioned and documented.

## 14. Required final answers

### Can the current system generate a genuine domain-specific Django backend?

**Only in a narrow CRUD sense.** It can emit a real Django/DRF backend whose models, fields,
FK/M2M relations, serializers, viewsets, migrations and basic API tests match an
evidence-backed contract. It cannot generate a genuine domain-specific application with
authentication, ownership, business rules, transactions, media, admin workflows or
ecommerce operations.

### Can the existing generic backend generator be reused?

**Yes, as a foundation, not as the full solution.** Reuse its contract validation, deterministic
Django scaffolding, migration/test generation, validator and smoke harness. Extend the field/
relation vocabulary and add services, permissions, constraints, admin/admin and environment
configuration. Do not duplicate its file-writing and safety mechanisms.

### Which architectural components must be introduced?

An evidence-backed semantic/capability layer, a versioned BackendSpec, an API contract
(OpenAPI/JSON Schema), a full-stack ecommerce Django generator, an auth/ownership layer, a
frontend data/auth layer, generated admin/migrations/seed, a real full-stack E2E harness,
and a readiness/repair policy.

### What must change in website reconstruction?

It must stop treating category/presentation as sufficient for a backend. It needs explicit
entity/workflow inference with evidence, an explicit approval/mode for full-stack generation,
a backend requirement plan, and a full-stack branch that preserves the current static
frontend as the default when no backend is justified.

### Recommended first implementation phase?

**Phase B: the evidence-backed semantic/capability layer.** It is the smallest phase that
unblocks correct backend design without guessing, does not alter the working static pipeline,
and prevents the larger generator from inventing hidden functionality.

## Appendix: findings index

| # | Finding | Status |
|---|---|---|
| F-01 | URL routing is shared by `main.py` argv and interactive input | Implemented |
| F-02 | Website path bypasses Manager/Architect/domain/CRUD | Implemented |
| F-03 | WebsiteSpec emits no entities | Missing by design |
| F-04 | WebsitePlan for Dukadoll has 0 resources and 111 unknowns | Verified |
| F-05 | Static website generator intentionally rejects `fetch`/XHR | Implemented for static mode |
| F-06 | Dukadoll bag is client-side only | Partial |
| F-07 | Deterministic Django scaffold supports scalar/FK/M2M CRUD | Implemented |
| F-08 | No auth, permissions, ownership, CORS, admin registration | Missing |
| F-09 | No image/file, OneToOne, constraints, filtering/pagination | Missing |
| F-10 | No business services/transactions/checkout | Missing |
| F-11 | Generic runtime smoke proves APIs, not browser UI | Partial |
| F-12 | Website build/Playwright proves static UI, not backend | Partial |
| F-13 | No canonical API contract artifact | Missing |
| F-14 | Legacy Todo scaffold/prompts remain in reachable code | Debt |
| F-15 | Working tree has massive uncommitted deletions | Risk |
| F-16 | No current execution/test results were produced by this audit | Unverified |

**Audit complete. No implementation was performed. Await explicit approval for Phase B.**
