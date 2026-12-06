# Domain-Aware Multi-Resource Generation — Architecture Upgrade Report

Date: 2026-11-11
Scope: replace the single-resource Todo pipeline with a validated, multi-resource domain contract that planning, scaffolding, generation, validation and runtime testing all consume.

---

## 1. Architecture diagnosis (pre-change)

The pipeline had one implicit assumption baked into five separate places: *a project is one resource with `title`, `description`, `completed`*.

| Stage | Symptom |
| --- | --- |
| `agents/planner.py` | Blueprint derived from a single `plan["resource"]` word, so only one app/page/component could ever be planned. |
| `agents/template_generator.py` | `generate()` / `generate_react_app()` wrote hardcoded `title/description/completed/created_at` models, serializers, forms and lists. |
| `agents/validator.py` | `validate_contract()` required exactly one backend app, exactly one API path and those same three fields. |
| `core/project_contract.py` | `infer_resource()` reduced any request to one noun; architecture metadata was validated but never handed to generators. |
| `core/smoke.py` | Derived its contract from whatever files existed, so it validated internal consistency only — a Todo app "passed" a shopping request. |
| `core/orchestrator.py` | No stage compared generated output with the approved plan; "READY" meant "it builds and runs". |

Net effect: domain information could not survive the pipeline. The evidence from the previous acceptance round (shopping/notes/inventory all producing Todo CRUD apps that passed 16 runtime checks) is explained entirely by this.

---

## 2. What was implemented

### 2.1 One domain contract is the single source of truth (`core/domain.py`, new)

* `FieldSpec` (name, type, required, default, max_length, choices, relation, related_to, on_delete) and `ResourceSpec` (name, api_path, page, components).
* `validate_resources()` enforces: snake_case names, ≤ 8 resources, ≤ 16 fields, scalar types (`str/text/int/float/decimal/bool/date/datetime`), `fk`/`m2m` relations whose `related_to` must exist, no FK cycles, no self-FK, valid `on_delete`, choices only on `str/int`, no contradictory `required` + `default`, and reserved names (`id`, `created_at`) rejected.
* Relationship spellings that real models emit are normalised (`type: "fk"`, `"foreign_key"`, `"many_to_many"`, `related_resource` / `references` / `target` aliases).
* `bind_architecture()` merges the architect's `backend_apps` / `frontend_pages` / `frontend_components` into the contract and rejects any architecture that does not cover every planned resource — architect metadata now reaches the generators instead of being discarded.
* `contract_from_plan()` / `DomainContract.to_plan()` round-trip the contract into the plan that every later stage reads.

### 2.2 Domain-correct deterministic scaffolding (`agents/domain_generator.py`, new)

`DomainTemplateGeneratorAgent` emits, per contract resource:

* Django app (`models.py`, `serializers.py`, `views.py`, `urls.py`, `apps.py`, `0001_initial.py`, `tests.py`) with real field types, `DecimalField(max_digits, decimal_places)`, `choices`, `ForeignKey(..., on_delete=...)`, `ManyToManyField`, and read-only `created_at`;
* serializers exposing reverse relations for child resources;
* `config/urls.py` exposing **one API prefix per resource**;
* React `pages/<Model>Page.jsx` + `components/<Model>Form|List|Item.jsx` per resource, and a single `api.js` whose helpers are generated from `api_names()` so frontend and backend cannot drift.

No domain nouns exist in this module: it is driven entirely by `ResourceSpec`/`FieldSpec`.

### 2.3 Planner, blueprint and generators are contract-driven

* `agents/manager.py` now asks the model for a full `resources[]` list (entities, fields, types, relations) with explicit rules (multiple entities, money = decimal, relationships declared, no invented features) and retries with the validation error.
* `agents/planner.py` / `agents/architecture.py` build tasks from every resource instead of one.
* `agents/backend_generator.py` and `agents/frontend_generator.py` receive the contract and describe the *actual* resources, fields and exact API helper names. The frontend prompt now states explicitly that `api.js` has no default export and lists the named functions to import.
* `core/project_contract.py` classifies, validates and carries `resources` + `domain_planned` provenance; Todo-specific inference only survives as a fallback when the planner omits a contract entirely, and that case is reported as PARTIAL.

### 2.4 Plan-to-output conformance (`agents/domain_validator.py`, new)

`validate_domain_conformance()` compares generated source against the contract and reports:

* **Backend**: app exists, `Model(models.Model)` defined, every contract field present with the expected Django field class, FK target correct, `choices` present, no undeclared fields, serializer fields + `created_at`, reverse-relation exposure, viewset, router registration, `/api/<path>/`, initial migration creating the model.
* **Frontend**: `api.js` uses `API_BASE`, calls every resource path, exports every expected helper; per resource the page and components exist, page uses form + list, `App.jsx` renders every page, every contract field is referenced, and unrequested fields (notably `completed`) are rejected.
* **Cross-cutting**: no `completed` anywhere in a non-Todo project.
* Import conformance: `App.jsx` imports from `./api.js` must exist as exports (this is what broke a production build in the previous round).

The validator runs it for backend-only stages, frontend stages and the final gate. A conformance failure is attributable to a file (`frontend/src/App.jsx`, `frontend/src/api.js`) so the existing repair loop can fix it.

### 2.5 Runtime contract covers the whole domain (`core/smoke.py`)

The smoke tester now reads *all* generated apps, pre-creates required FK parents, and adds per-resource and per-relationship checks to the CRUD suite:

* one API contract per resource (`api_path`, fields, required fields);
* create/retrieve/patch/replace/delete/404 verification per resource;
* FK checks: create parent → child accepted, unknown id rejected with 400;
* M2M checks: payload sent as a list of ids;
* numeric comparison for decimal round-trips (`"42.00"` vs `42`);
* frontend proxy checks per resource through the Vite dev server.

Check counts therefore scale with the domain: 17 (1 resource) → 82 (6 resources) instead of a flat 16.

### 2.6 Failure paths stay safe

* Truncated model components are rejected before an npm build (`_complete_component`), keeping the validated scaffold.
* Any stage that still fails validation restores the last validated deterministic scaffold and re-validates.
* Final success requires static validation **and** conformance **and** runtime integration; a plan without a domain contract is reported as `PARTIAL`, never `READY`.

---

## 3. Verification — four real LLM acceptance runs

Each run used the real provider chain (Groq → Gemini), real `pip install`, `manage.py makemigrations --check`, `migrate`, `manage.py test`, a real `npm install` + `vite build`, and the runtime integration suite. Logs: `acceptance2/<app>/generation.log`, outputs: `acceptance2/<app>/output/<project>/`.

| Application | Planned resources | Fields | Runtime checks | Result |
| --- | --- | --- | --- | --- |
| Todo | `task` | 3 | 17 | READY |
| Notes | `note`, `tag` (M2M) | 5 | 30 | READY |
| Shopping | `category`, `product`, `cart`, `cart_item`, `order`, `order_item` (4 FK) | 14 | 82 | READY |
| Inventory | `product`, `supplier`, `stock_movement` (2 FK) | 10 | 43 | READY |

Observed generated models (actual files):

```
todo      Task(title, description, completed, created_at)
notes     Note(title, body, pinned, tags:M2M(Tag), created_at);  Tag(name, created_at)
shopping  Category(name); Product(name, description, price:Decimal, category:FK, ...)
          Cart(is_active); CartItem(cart:FK, product:FK, quantity)
          Order(total_amount:Decimal); OrderItem(order:FK, product:FK, quantity, unit_price:Decimal)
inventory Product(sku, price:Decimal, quantity); Supplier(name, contact_info)
          StockMovement(product:FK, supplier:FK, quantity, movement_type, timestamp)
```

Frontend pages generated: `NotePage/TagPage`; `Category/Product/Cart/CartItem/Order/OrderItemPage`; `Product/Supplier/StockMovementPage`. A scan for the string `completed` in the notes, shopping and inventory `frontend/src` and `backend/apps` returns **no files**.

### 3.1 Requested report sections

**Technical correctness — PASSED**
Python compiles cleanly (`compileall`); both React builds and both Django check/migrate paths succeed for all four projects; no stage fell back to the scaffold in the final runs.

**Domain correctness — PASSED**
Four different resource graphs with domain-specific fields (price/Decimal, SKU, movement type, M2M tags), 6 resources and 4 foreign keys in the shopping project. No Todo field appears outside the Todo project.

**Plan conformance — PASSED**
`plan conformance: passed (1/2/6/3 resources)` on all four runs, measured from generated source, not from the model's own claim.

**Backend correctness — PASSED**
Per-resource `manage.py check`, no pending migrations, `manage.py test`, plus live CRUD and relationship checks against a migrated isolated database. FK acceptance and 400 rejection verified on every relation.

**Frontend correctness — PASSED**
`npm run build` succeeded; every page/component/helper exists, `App.jsx` uses only real `api.js` exports, field names match the backend contract, and all resources were exercised through the Vite proxy.

**Runtime integration — PASSED**
17 / 30 / 82 / 43 checks (Todo / Notes / Shopping / Inventory). Servers are started on free ports, proxied through Vite, and stopped afterwards.

**Test results — PASSED**
`python -m unittest test_domain test_reliability test_scaffold test_smoke test_router`
→ **82 tests, OK** (new: `test_domain.py` 27 tests covering contract validation, architecture binding, deterministic generation for four domains, conformance failures, plus the FK-alias and analyzer cases).

**Remaining limitations**
1. Provider variance is still real: one shopping run died on a provider outage and one on an invalid `project_name`; both were retried and passed. Planner retries cover schema errors, not outages.
2. Model-written `App.jsx` is still replaced by the validated scaffold whenever the response is truncated or imports a non-existent export. This is safe but means the LLM's visual composition is not guaranteed to survive.
3. Runtime checks prove contract-level behaviour (CRUD, relations, field round-trips), not business rules such as cart totals, stock balances or order pricing.
4. Frontend conformance is static (files, identifiers, field references) plus a production build and proxy calls; it is not a DOM/visual assertion.
5. The contract allows ≤ 8 resources, ≤ 16 fields, one FK target per field, no FK cycles and no self-FK; larger or cyclic models are rejected.
6. `Partial` is still reachable: if the planner returns no `resources`, the domain is inferred from the prompt and the run reports PARTIAL.

---

## 4. Files changed

New: `core/domain.py`, `agents/domain_generator.py`, `agents/domain_validator.py`, `test_domain.py`, `acceptance2/run_app.py`.

Modified: `agents/planner.py`, `agents/architecture.py`, `agents/manager.py`, `agents/template_generator.py`, `agents/backend_generator.py`, `agents/frontend_generator.py`, `agents/validator.py`, `core/project_contract.py`, `core/orchestrator.py`, `core/smoke.py`, `test_smoke.py`, `test_scaffold.py`, `test_reliability.py`.
