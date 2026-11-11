# Failure Catalog — independent audit, 2026-11-11

Every entry was reproduced in this audit. Production code was **not** modified.
Paths are workspace-relative. `F*` identifiers are referenced from
`DOMAIN_QUALITY_AUDIT_REPORT.md`.

Test classifications: **unit** (in-process, no network), **mocked** (providers
replaced by fixtures), **real LLM** (Groq/Gemini), **static** (source/files
inspected), **runtime** (servers started, HTTP/browser exercised).

---

## F1 — CRITICAL — Multi-resource React scaffold swaps List/Item component roles

**Where** `agents/domain_generator.py:543-545`

```python
form, item, listing = resource.component_names          # returns [Form, List, Item]
files[f"src/components/{item}.jsx"] = self._item_source(...)      # row renderer → XList.jsx
files[f"src/components/{listing}.jsx"] = self._list_source(...)   # list wrapper → XItem.jsx
```

`ResourceSpec.component_names` (`core/domain.py:125-130`) returns
`[Form, List, Item]`, so `item` receives `"…List"` and `listing` receives
`"…Item"`. The row renderer is written to `XList.jsx` and the list wrapper to
`XItem.jsx`.

**Effect** Every page does `<XList items={items} />`, but `XList` is the row
component (`{ item }`). React throws on the first render and the whole page
unmounts: **all resource pages of every multi-resource frontend are blank**.

**Evidence**
* Static, all six deterministic scenarios: `audit/logs/frontend_all.log`
  (`[FAIL] component roles match names: …List.jsx is used as a list but consumes 'item'`).
* Deterministic reproduction (no LLM):
  `venv/Scripts/python.exe audit/repro_frontend_naming.py`
  → `audit/logs/repro_frontend_naming.log` shows 15 files, every `XList.jsx`
  with `props=(item, …)` and every `XItem.jsx` with `props=(items, …)`.
* Runtime, browser (Chromium via the preview panel), appointment project served
  by Django + Vite:
  `TypeError: Cannot read properties of undefined (reading 'name') at CustomerList`
  (`audit/logs/ui_runtime_check.md`). Page body rendered only the nav.
* Same defect in the previously "READY" projects:
  `acceptance2/shopping/output/*/frontend/src/components/CategoryList.jsx`
  is `function CategoryList({ item, … })`.

**Severity** Critical. `npm run build` succeeds, `index.html` is served, and the
API/proxy checks pass, so nothing in the pipeline detects it.

**Repro**
```
venv/Scripts/python.exe audit/repro_frontend_naming.py
# then, for the appointment project:
cd "audit/generated_outputs/appointment/output/Audit Appointment Booking/backend"
.../venv/Scripts/python.exe manage.py runserver 127.0.0.1:8000 --noreload
cd ../frontend && npm run dev -- --port 5199
# open http://localhost:5199 → blank page, console TypeError
```

---

## F2 — CRITICAL — Legitimate `"completed"` enum value is rejected as a Todo field

**Where** `agents/domain_validator.py:223-234` (`_reject_unrequested_fields`) and
`:215-218` (frontend variant). The check scans **every** backend `.py` file and
**every** frontend `.jsx/.js` for the word `completed` whenever the contract has
no field named `completed`.

**Effect** Any domain whose `status`/`priority`/`state` choices include
`"completed"` (appointment, order, enrollment, project) is rejected at the
backend stage. The fixer cannot repair it ("Fixer could not produce a safe
repair"), the backend stage is discarded and the project ends **FAILED**.

**Evidence**
* Real LLM, canonical restaurant prompt:
  `audit/logs/llm_restaurant.log:364-368`
  `Backend template failed validation: [conformance] models.py contains the unrequested field 'completed'`.
  Planner output and architecture were otherwise correct (5 resources), and the
  generated `order/models.py` merely had
  `choices=[("pending",…),("preparing",…),("ready",…),("completed",…),("cancelled",…)]`.
* All six deterministic scenarios declare such a choice; the audit had to load
  `audit/shims.py` (audit-only monkey-patch, see `audit/run_scenario.py:46`) to
  evaluate anything past the backend stage. The shim is **not** production code
  and its use is recorded in every scenario log (`AUDIT SHIM ACTIVE: …`).

**Severity** Critical: it blocks legitimate domains and makes the pass/fail
result depend on a single vocabulary word.

**Repro**
```python
from core.domain import contract_from_plan
from agents.domain_validator import validate_domain_conformance  # after generating
# any contract with choices ["open","completed"] reproduces the rejection
```
or simply run the real-LLM restaurant scenario: `audit/run_llm.py restaurant`.

---

## F3 — HIGH — Smoke harness sends an ISO datetime for `DateField`, then "repairs" the model

**Where** `core/smoke.py:44-45` maps `DateField` to kind `"datetime"`;
`core/smoke.py:114-115` returns `"2024-01-01T00:00:00Z"` for that kind.

**Effect** Any **required** `date` field makes the runtime contract fail:
`POST /api/expenses/ -> 400 {"spent_on":["Date has wrong format. Use one of these formats instead: YYYY-MM-DD."]}`.
The failure is then attributed to `backend/apps/expense/views.py`, and the fixer
writes a `create()` override into the generated app (misdiagnosis, generated
code mutated) — and the `PUT` check fails identically, so the project still ends
FAILED. The generated React form correctly uses `<input type="date">`
(`YYYY-MM-DD`), so the harness, not the app, is wrong.

**Evidence** `audit/logs/scenario_expense.log:60-73` (3 failed checks),
`:100-174` (fixer response, patched `views.py`, second FAILED run),
`audit/logs/scenario_expense.log` tail `Project generation did NOT complete successfully.`
The expense scenario is the only one of six with a required `date` field, and
the only deterministic run with `exit_code=1`.

**Severity** High: false negative for a common domain type, plus code mutation
of the artifact under test.

**Repro** `venv/Scripts/python.exe audit/run_scenario.py expense`

---

## F4 — HIGH — `FileWriterAgent` writes outside the workspace when given a `Path`

**Where** `agents/file_writer.py` (`write_file`):

```python
if hasattr(project_root, "root"):
    project_root = project_root.root
```

`pathlib.Path` always has `.root` (`"\"` on Windows, `"/"` on POSIX), so a
`Path` argument collapses to the filesystem root and the containment check then
passes for `<root>/backend/...`.

**Effect** Generated files land in `C:\backend\...` instead of the workspace.
During this audit the test created `C:\backend`; it was removed immediately
(`rm -rf /c/backend`). The expected workspace file was never written.

**Evidence** `audit/logs/reliability_tests.log`
`FAIL: test_valid_generated_path_is_written_inside_the_workspace`
(`expected D:\Temp\tmp…\backend\apps\x\models.py`).

**Severity** High (writes outside the isolated workspace). Production callers
currently pass a workspace object, so the defect is latent rather than active.

---

## F5 — HIGH — Provider outage escapes `build_project` as an exception

**Where** `agents/manager.py:85` → `core/providers/router.py:46` raises
`RuntimeError("All AI providers failed …")`; `core/orchestrator.py:207-208`
calls `plan_project` / `design` with no exception handling.

**Effect** A real run died with a traceback instead of returning a classified
failure (exit 1, no `PARTIAL`/`FAILED` result object):
`Groq returned empty` → `Gemini failed: 500 INTERNAL` →
`RuntimeError: All AI providers failed for agent: planner`.

**Evidence** `audit/logs/llm_library.log` (full traceback, `run_llm.py:46`);
audit run recorded `pipeline_success: null`, `exit_code: 1`, 40.1 s.
Mocked regression: `audit/logs/reliability_tests.log`
`ERROR: test_orchestrator_does_not_crash_when_the_architect_provider_fails`.

**Severity** High: an infrastructure hiccup is indistinguishable from a crash.

---

## F6 — HIGH — Two different `ArchitectureContractError` classes

**Where** `core/domain.ArchitectureContractError` and
`core/project_contract.ArchitectureContractError` are separate classes.

**Effect** `except ArchitectureContractError` in one module does not catch the
other; architect-retry behaviour depends on which module raised.

**Evidence** `FAIL: test_architecture_error_is_a_single_class` in
`audit/logs/reliability_tests.log`:
`<class 'core.domain.ArchitectureContractError'> is not <class 'core.project_contract.ArchitectureContractError'>`.
Mitigated in practice by broad `except`/duck-typing, but it is a real trap.

---

## F7 — MEDIUM — Architecture component binding collides on substring matches

**Where** `core/domain.py:422-432` (`bind_architecture`): components are matched
with `token in name.lower()` and `name.lower().endswith(<suffix>)`.

**Effect** For resources `order` and `order_item`, `order_item` accepts
`OrderItem` (which belongs to `order`) as its Item component. The contract then
plans 15 files but only 14 unique names, and `OrderItemItem.jsx` is never
produced — the exact anomaly observed in
`audit/generated_outputs/restaurant/…/frontend/src/components/`.

**Evidence** `venv/Scripts/python.exe audit/repro_architecture_component_binding.py`
→ `audit/logs/repro_architecture_binding.log`:
`order_item -> ['OrderItemForm', 'OrderItemList', 'OrderItem']`,
`duplicates: ['OrderItem']`, `expected file 'OrderItemItem.jsx' planned: False` (exit 1).
Consequence in the real output: `[FAIL] page set (order_item): missing: OrderItemItem.jsx`.

**Severity** Medium on its own, Critical in combination with F1 (both must be
fixed for `order`/`order_item` domains to render).

---

## F8 — MEDIUM — Frontend conformance ignores identifiers the backend lacks

**Where** `agents/domain_validator.py` frontend checks verify that contract
fields are referenced, but never that the frontend does not reference extra
fields.

**Effect** A frontend field or API call absent from the backend passes
conformance. Deliberate mismatch fixture (`price` printed but not modelled) is
reported as conforming (`errors == []`).

**Evidence** `FAIL: test_frontend_field_that_backend_lacks_is_reported` in
`audit/logs/conformance_mismatch.log:16-21`.

---

## F9 — MEDIUM — Unknown/typo'd field keys silently change semantics

**Where** `core/domain.py` `FieldSpec` construction ignores unknown keys.

**Effect** `{"name": "title", "type": "str", "requried": true}` is accepted and
the field becomes optional instead of mandatory — validation cannot detect the
typo, and the generated model differs from what the planner intended.

**Evidence** `FAIL: test_typo_in_a_field_key_must_not_silently_change_semantics`
(`DomainContractError not raised`), `audit/logs/adversarial_contract.log:48-54`.

---

## F10 — MEDIUM — Optional decimal/int fields are generated as required columns

**Where** `agents/domain_generator.py` model field rendering (optional handling
applies `null=True` to some types only).

**Effect** A planner field without `required` becomes a mandatory DB column:
`amount = models.DecimalField(max_digits=12, decimal_places=2)` with no
`null=True/blank=True`. Same for int. The planner cannot express "optional
money".

**Evidence** `FAIL: test_optional_decimal_field_is_optional_in_the_model`
(`'null=True' not found in '    amount = models.DecimalField(max_digits=12, decimal_places=2)'`).

---

## F11 — MEDIUM — Plan-to-output conformance never compares the plan with the request

**Where** `agents/domain_validator.py` + `core/orchestrator.py`: conformance is
measured contract→output. Nothing checks that the planner's `resources[]` cover
what the user asked for.

**Effect** A plan that omits `book`, `author`, `member` and `loan` for a library
request is still "conformant": the generated (thin) contract matches the
generated output. Only the retry prompt nudges the model, and a thin-but-valid
plan is accepted.

**Evidence** `FAIL: test_plan_that_misses_required_resources_is_not_detected`
(`{"book","author","member","loan"}.issubset(declared)` is False, exit 0 pipeline).

---

## F12 — MEDIUM — Python keywords accepted as field names

**Where** `core/domain.py` reserved-name check covers `id`, `created_at` and
non-identifiers, but not Python keywords.

**Effect** A field named `class` passes validation and produces syntactically
invalid `models.py`; the failure surfaces later as a compile error.

**Evidence** `FAIL: test_python_keywords_must_not_reach_the_generator`
(`DomainContractError not raised`), `audit/logs/adversarial_contract.log:75-82`.

---

## F13 — MEDIUM — Implied business rule: reversed appointment window accepted

**Where** generated `appointment` app (no `clean()`/serializer validation);
nothing in the planner output or contract requests validation.

**Effect** `POST {starts_at: 2026-01-01T11:00Z, ends_at: 2026-01-01T10:00Z}` → **201**.
A booking app that stores an end before its start is data-corrupting for the
stated use case; classify as **reasonably implied, not implemented**.

**Evidence** `audit/logs/business_appointment.json`
`[FAIL] ends_at_after_starts_at :: POST reversed window -> 201`.

---

## F14 — LOW — Every generated app is titled "Todo App"

**Where** `templates/react/index.html:3` hardcodes `<title>Todo App</title>`;
`index.html` is part of every scaffold.

**Evidence** Chromium page title `Todo App` for the appointment project
(`audit/logs/ui_runtime_check.md`). Cosmetic, but it is visible Todo residue in
a domain-agnostic pipeline.

---

## F15 — LOW — Hardcoded Todo copy remains in the single-resource fallback

**Where** `agents/validator.py:12,300`, `agents/frontend_generator.py:73`,
`agents/backend_generator.py:21`, `agents/template_generator.py` (legacy
single-resource templates) still name `title/description/completed`.

**Effect** The fallback path (planner without `resources`) can still emit a
Todo-shaped app for a non-Todo request, and the acceptance2 Todo project uses
this path. Not reachable for validated multi-resource plans, but it is the
"generic renamed resource" risk the report claims is gone.

**Evidence** `acceptance2/todo/output/Simple Todo App/…` uses
`Task(title, description, completed, created_at)` and the single-resource
scaffold (`TaskItem.jsx` present, no role swap).

---

## Severity summary

| ID | Severity | Area | Class |
| --- | --- | --- | --- |
| F1 | Critical | Frontend generation | static + runtime (browser) |
| F2 | Critical | Conformance gate | real LLM + unit |
| F3 | High | Runtime harness | runtime |
| F4 | High | File writer safety | unit |
| F5 | High | Provider failure path | real LLM + mocked |
| F6 | High | Error taxonomy | unit |
| F7 | Medium | Architecture binding | unit |
| F8 | Medium | Frontend conformance | unit |
| F9 | Medium | Contract validation | unit |
| F10 | Medium | Model generation | unit |
| F11 | Medium | Plan provenance | unit |
| F12 | Medium | Contract validation | unit |
| F13 | Medium | Business logic | runtime |
| F14 | Low | Templates | runtime (browser) |
| F15 | Low | Legacy fallback | static |
