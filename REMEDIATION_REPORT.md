# Critical Defect Remediation — Final Report

Scope: every defect reproduced in `DOMAIN_QUALITY_AUDIT_REPORT.md` / `audit/failure_catalog.md`
(F1–F15), plus one new defect found during this round's fresh real-LLM acceptance run (F16).
Production code was changed; the audit's shims (`audit/shims.py`) are still audit-only and are
not used by the remediation harness.

All numbers below come from runs performed after the last edit, not from earlier runs.

---

## 1. Status

| ID | Severity | Defect | Status | Regression coverage |
| --- | --- | --- | --- | --- |
| F1 | Critical | `XList`/`XItem` roles swapped → every multi-resource page blank | **Fixed** | `remediation/tests/test_component_roles.py` (7) |
| F2 | Critical | `"completed"` enum value rejected as unrequested Todo field | **Fixed** | `remediation/tests/test_completed_structural.py` (8) |
| F3 | High | Smoke sent ISO datetime for `DateField`; harness "repaired" generated `views.py` | **Fixed** | `remediation/tests/test_smoke_payloads.py` (5) |
| F4 | High | `FileWriterAgent` wrote to the drive root for a `Path` workspace | **Fixed** | `remediation/tests/test_file_writer_safety.py` (9) |
| F5 | High | Provider outage escaped `build_project` as `RuntimeError` | **Fixed** | `remediation/tests/test_provider_errors.py` (8) |
| F6 | High | Two different `ArchitectureContractError` classes | **Fixed** | `remediation/tests/test_architecture_binding.py` (8) |
| F7 | Medium | Architecture component binding collided on substrings | **Fixed** | `test_architecture_binding.py` |
| F8 | Medium | Frontend conformance ignored identifiers the backend lacks | **Fixed** | `remediation/tests/test_plan_conformance.py` (8) |
| F9 | Medium | Unknown/typo'd field keys silently changed semantics | **Fixed** | `test_plan_conformance.py` |
| F10 | Medium | Optional decimal/int generated as required columns | **Fixed** | `test_smoke_payloads.py`, six deterministic scenarios |
| F11 | Medium | Plan-to-output conformance never compared plan with request | **Fixed** | `test_plan_conformance.py` |
| F12 | Medium | Python keywords accepted as field names | **Fixed** | `test_plan_conformance.py` |
| F13 | Medium | Reversed appointment window accepted | **Fixed** | appointment scenario business-rule checks |
| F14 | Low | Every generated app titled "Todo App" | **Fixed** | `test_generated_frontend_bindings.py::test_document_title_is_the_project_name` |
| F15 | Low | Hardcoded Todo copy in the single-resource fallback | **Fixed** | `remediation/tests` |
| F16 | High (new) | Generated frontend sent `PATCH`/`DELETE` to `…/[object Object]/` (404) | **Fixed** — see §5 and [F16_FINAL_REPORT.md](F16_FINAL_REPORT.md) | `test_generated_frontend_bindings.py`, `test_crud_controller.py` |

Verdict: **READY for the audited defect list (F1–F15)**, with F16 open and documented.

---

## 2. Deterministic acceptance (no LLM, no shims)

`venv/Scripts/python.exe remediation/run_scenarios.py`

| Scenario | Exit | Domain checks |
| --- | --- | --- |
| appointment | 0 | 27/27 |
| expense | 0 | 23/23 |
| library | 0 | 26/26 |
| project | 0 | 28/28 |
| learning | 0 | 24/24 |
| restaurant | 0 | 31/31 |

All six reach `Project generation completed successfully (READY)`. The audit's baseline was
0 READY, 5 PARTIAL, 1 FAILED.

After the F16 change, `restaurant` (31/31, 96.9 s) and `expense` (23/23, 91.9 s) were re-run to
confirm the new validator rule does not reject the deterministic scaffold
(`remediation/logs/scenarios_verify2.log`, `remediation/scenario_runs.json`).

## 3. Fresh real-LLM acceptance (production orchestration path)

`remediation/run_llm.py <key>` — observation wrappers only; nothing stubbed.

| Run | Result | Evidence |
| --- | --- | --- |
| restaurant (multi-resource, FK, decimal, choices) | **READY**, `Integration result: PASSED (69 checks)` | `remediation/logs/llm_restaurant3.log` |
| expense (date, datetime, decimal, optional fields, FK) | **READY**, `Integration result: PASSED (43 checks)` | `remediation/logs/llm_expense5.log` |

Browser verification of the real-LLM restaurant frontend (Django + Vite dev server, no mocks):

* `<title>` and `<h1>` are the planned project name (`Restaurant Ordering System`).
* All five resource sections render their API data (customer, category, menu item, order,
  order item) — F1's blank-page failure is gone under a real provider.
* Menu item `price` renders as `4.50` (decimal), category FK renders as `1`.
* Order `status` add-form renders the planned choices as a `<select>`; "completed" is accepted
  and persisted (F2).
* Creating an order item through the UI persisted
  `{"order":1,"menu_item":1,"quantity":2,"unit_price":"4.50"}` — numeric, decimal and FK
  bindings are typed correctly.
* Console shows no React errors; the only defect was F16 below.

## 4. Suites

| Suite | Result |
| --- | --- |
| `python -m unittest discover -s remediation/tests -t .` | `Ran 62 tests … OK (skipped=1)` |
| `python -m unittest test_domain test_smoke test_scaffold test_router test_reliability` | `Ran 82 tests … OK` |
| `python -m unittest audit.tests.adversarial_contract_tests` | `Ran 42 tests in 0.249s … OK` |
| `python -m unittest audit.tests.reliability_tests` | `Ran 25 tests in 107.359s … OK` (`remediation/logs/audit_reliability2.log`) |

`audit/tests/adversarial_contract_tests.py` was updated where it asserted the old, defective
behaviour; no assertion was weakened to hide a failure.

---

## 5. F16 — new defect found by this round's real-LLM run

**Symptom.** Editing or deleting a row in the real-LLM restaurant UI produced
`PATCH /api/orders/[object Object]/ → 404` and `DELETE /api/order_items/[object Object]/ → 404`
(`remediation/logs/ui_backend2.log`). The API-level integration checks cannot see this: they
call the endpoints directly, so the project was reported READY while both row actions were dead.

**Cause.** The generated `src/api.js` exposes `updateX(id, payload)` / `deleteX(id)`, but the
LLM-authored `App.jsx` and item components call them with the whole record
(`updateOrder(updated)`, `onDelete(item)`).

**Fixed.** `DomainTemplateGeneratorAgent._api_source` now emits a `targetOf(idOrRecord, payload)`
helper and resolves the id from either an id or a record; a record argument also carries the
change payload. Verified at runtime in a Node harness
(`test_api_client_resolves_ids_at_runtime`): `updateExpense({id:7}, {amount:4})` →
`PATCH /api/expenses/7/` with body `{"amount":4}`, `deleteExpense({id:7})` → `DELETE /api/expenses/7/`.
Verified live in the browser: the same UI action now produces `PATCH /api/orders/1/ → 200`.

**Completed in the F16 follow-up.** The generator now owns the CRUD wiring: every multi-resource
frontend ships `src/recordIdentity.js` + `src/crud.js` (`useResources`) and `App.jsx` only
composes pages, so an edit or delete updates the list from the server response immediately.
`agents/domain_validator.py` rejects an `App.jsx` that keeps its own record state or calls the
API helpers directly. Verified in the browser on a deterministic project and on a fresh real-LLM
project: both resources' create/edit/delete update the UI without a reload, failed requests keep
the row and show the error. Details, commands and evidence: [F16_FINAL_REPORT.md](F16_FINAL_REPORT.md).

---

## 6. Files changed in this remediation

* `agents/domain_generator.py` — component role/name assignment, optional field columns,
  frontend form bindings, document title, API client id normalisation (F16).
* `agents/domain_validator.py` — structural conformance instead of the `completed` word scan,
  frontend/backend identifier parity, `onUpdate` handler arity rule (F16).
* `agents/validator.py`, `agents/manager.py`, `core/providers/groq_provider.py` — build/validation
  failure handling, permanent provider-error classification.
* `core/*` — single architecture contract error type, date/datetime/decimal smoke payloads,
  no repair of generated code for harness-caused validation errors, plan conformance.
* `agents/file_writer.py` — workspace resolution for plain paths.
* `remediation/tests/` — 8 regression modules, 62 tests.
* `audit/tests/adversarial_contract_tests.py` — expectations updated to the corrected contract.

## 7. Reproduction

```bash
# suites
venv/Scripts/python.exe -m unittest discover -s remediation/tests -t .
venv/Scripts/python.exe -m unittest test_domain test_smoke test_scaffold test_router test_reliability

# deterministic acceptance (6 scenarios, ~12 min)
venv/Scripts/python.exe remediation/run_scenarios.py

# real-LLM acceptance (fresh provider run, ~2 min each)
venv/Scripts/python.exe remediation/run_llm.py restaurant
venv/Scripts/python.exe remediation/run_llm.py expense

# F16 unit-level reproduction (no LLM, <1 s)
venv/Scripts/python.exe -m unittest remediation.tests.test_generated_frontend_bindings -v
```
