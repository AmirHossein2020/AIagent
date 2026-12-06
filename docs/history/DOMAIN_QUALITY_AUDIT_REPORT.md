# Independent Domain Quality Audit — AI Developer

Date: 2026-11-11
Scope: verify `DOMAIN_UPGRADE_REPORT.md`; stress the domain contract; test whether the
system generalises beyond Todo / Notes / Shopping / Inventory.
Auditor stance: independent. Production code was **not** modified, no commit was made,
no existing output, log or report was overwritten.

**Verdict: NOT READY for the next development stage.**
Two critical defects are reproducible: every multi-resource React frontend renders a
blank page (F1), and a legitimate `status` value `"completed"` aborts the backend gate
(F2). Backend generation, domain modelling and contract validation are otherwise in
good shape.

---

## 1. Executive summary

What was executed:

| Activity | Count / result |
| --- | --- |
| Existing repository suite (re-run) | **82 tests, OK**, exit 0 |
| New adversarial contract tests | 41 tests — 37 pass, **4 fail** |
| Plan-to-output mismatch tests | 13 tests — 12 pass, **1 fail** |
| Reliability / failure-injection tests (mocked providers) | 25 tests — 22 pass, **2 fail, 1 error** |
| Deterministic end-to-end generations (6 new domains) | 6 runs — 5 exit 0, **expense exit 1** |
| Independent frontend verification (npm + static contract) | 78 checks — 71 pass, **7 fail** |
| Backend/database verification (6 projects × 5 Django commands) | 30/30 exit 0 |
| Business-rule checks | 12 pass, **1 fail**, 1 not applicable |
| Fresh real-LLM generations | **4 runs** — 2 pipeline success, 2 failed |
| Browser runtime check of a generated UI | **1 run — FAIL** (blank page, `TypeError`) |

Headline findings:

1. **F1 (critical)** — the deterministic multi-resource React scaffold writes the row
   renderer to `XList.jsx` and the list wrapper to `XItem.jsx`
   (`agents/domain_generator.py:543-545` unpacks `component_names` in the wrong order).
   Every page renders `<XList items={items}>`, so React throws and the page is blank.
   Confirmed in a real browser and reproducible without any LLM.
2. **F2 (critical)** — `agents/domain_validator.py:223-234` rejects the word
   `completed` anywhere in backend source unless the contract declares such a field.
   A `status` choice containing `"completed"` (appointment, order, enrolment, project)
   fails the backend stage; the real-LLM restaurant run died exactly there.
3. **F3 (high)** — `core/smoke.py` sends an ISO datetime for `DateField`, so any
   required `date` field fails the runtime contract; the repair agent then writes a
   `create()` shim into the generated app instead of fixing the harness.
4. **F4 (high)** — `FileWriterAgent` treats any `pathlib.Path` as a workspace object
   (`hasattr(p,"root")` is always true) and writes to the **filesystem root**.
5. **F5 (high)** — a provider outage escapes `build_project` as a `RuntimeError`
   traceback instead of a classified failure (observed live in the library run).
6. Domain modelling itself generalises well: six new domains produced 4–5 correct
   resources each with correct field types and FK/M2M targets; two real-LLM runs
   produced appropriate, non-Todo domains.

### Claim verification against `DOMAIN_UPGRADE_REPORT.md`

| Claim | Independent result |
| --- | --- |
| "82 tests, OK" | **Confirmed** — re-ran `python -m unittest test_domain test_reliability test_scaffold test_smoke test_router` → `Ran 82 tests … OK` (141.8 s). |
| "4 real-LLM acceptance runs READY (Todo/Notes/Shopping/Inventory)" | **Not reproducible as stated.** Re-inspecting the stored artifacts: all four backends pass their own tests, but the three multi-resource frontends (notes, shopping, inventory) have the F1 role swap (`acceptance2/shopping/…/CategoryList.jsx` is `function CategoryList({ item, … })`), and the Todo project uses the legacy single-resource scaffold. Builds pass; the UIs cannot render. The audit did **not** re-execute those four runs (they are existing artifacts); classification: static re-inspection. |
| "Runtime checks scale 17 → 82" | Counts confirmed in the stored logs (`17/30/43/82`). They do not include rendering: the integration suite only checks `index.html` is served plus API/proxy calls. |
| "Frontend correctness — PASSED" | **Not supported.** Static files/helpers exist and `npm run build` succeeds, but the rendered application is broken (F1, browser evidence). |
| "No Todo field outside the Todo project" | **True for `acceptance2` multi-resource outputs** (grep for `completed` returns only the Todo project). Achieved, however, by a word-level check that also rejects legitimate enum values (F2). |
| "Plan conformance measured from generated source" | **True, but only contract→output.** Nothing compares the user request with the planner's resource list; a thin plan passes (F11). |
| "Failure paths stay safe / never READY on failure" | **Holds in every failure I injected**: all failing runs returned non-zero and printed `Project generation did NOT complete successfully`. Two exceptions escape as crashes (F5) and the file writer can write outside the workspace (F4). |

---

## 2. Repository state

```
$ git rev-parse HEAD
2accd815d6ae906713e469bc755586aef8848d8d
$ git branch --show-current
main
$ git status --porcelain | grep -v __pycache__ | wc -l
23
```

Working tree at audit start: dirty. 13 modified tracked files belong to the domain
upgrade (`agents/architecture.py`, `backend_generator.py`, `frontend_generator.py`,
`manager.py`, `planner.py`, `template_generator.py`, `validator.py`,
`core/orchestrator.py`, `core/project_contract.py`, `core/smoke.py`,
`test_reliability.py`, `test_scaffold.py`, `test_smoke.py`) plus untracked
`core/domain.py`, `agents/domain_generator.py`, `agents/domain_validator.py`,
`acceptance/`, `acceptance2/`, `DOMAIN_UPGRADE_REPORT.md`.

No production file was edited by this audit (newest production mtime 2026-11-11 01:11,
before the baseline run at 01:35). All new work lives under `audit/`.
Nothing was committed.

---

## 3. Test environment and exact commands

* Windows, Git Bash; Python 3.11 (`venv/Scripts/python.exe`), Node v22.18.0, npm 10.9.3.
* Existing virtualenv reused; no dependency changes; no API keys printed or written to logs.
* Providers: Groq `openai/gpt-oss-20b` (primary), Gemini `gemma-4-26b-a4b-it` (fallback).

```
# existing suite (classification: unit/static/runtime, no network for deterministic tests)
python -m unittest test_domain test_reliability test_scaffold test_smoke test_router -v
  > audit/logs/baseline_suite.log

# adversarial contract tests (unit, in-process)
python -m unittest audit.tests.adversarial_contract_tests -v
  > audit/logs/adversarial_contract.log

# plan-to-output mismatch fixtures (unit, temp workspaces)
python -m unittest audit.tests.conformance_mismatch_tests -v
  > audit/logs/conformance_mismatch.log

# failure recovery (mocked providers, no network, 243 s)
python -m unittest audit.tests.reliability_tests -v
  > audit/logs/reliability_tests.log

# six deterministic end-to-end scenarios (production orchestrator, fixture plans)
python audit/run_all_scenarios.py
  > audit/logs/all_scenarios.log        # per-run logs: audit/logs/scenario_<name>.log

# four real-provider runs through Orchestrator.build_project
python audit/run_llm_all.py
  > audit/logs/all_llm.log              # per-run logs: audit/logs/llm_<name>.log

# backend verification (compileall, check, makemigrations --check, migrate, test)
python audit/verify_backend.py <scenario> ...   > audit/logs/backend_<name>.json

# independent frontend verification
python audit/verify_frontend.py                 > audit/logs/frontend_all.log

# business rules against the live APIs
python audit/business_rules.py <scenario> ...   > audit/logs/business_<name>.json

# reproductions
python audit/repro_frontend_naming.py           > audit/logs/repro_frontend_naming.log
python audit/repro_architecture_component_binding.py
                                                > audit/logs/repro_architecture_binding.log
```

Aggregation: `python audit/aggregate.py` → `audit/test_results.json`,
`audit/audit_summary.json`.

---

## 4. Existing suite results

`audit/logs/baseline_suite.log`:

```
Ran 82 tests in 141.840s
OK
```

Exit code 0 (`audit/logs/baseline_suite.exit`). Classification: unit/static/runtime,
local only. **PASS** — and this is the core of the problem: the suite passes while a
generated UI cannot render, because no test asserts component *roles* or rendering.

---

## 5. Adversarial contract test results

41 tests (`audit/logs/adversarial_contract.log`, `Ran 41 tests … FAILED (failures=4)`).
Every case is in-process against `core.domain` / the generator, fixtures in
`audit/tests/adversarial_contract_tests.py`.

| # | Required case | Test | Result |
| --- | --- | --- | --- |
| 1 | Missing resources array | `MissingOrEmptyResources.test_missing_resources_is_never_reported_as_planned` | PASS (not planned, PARTIAL path) |
| 2 | Empty resources array | `…empty_resources_array_is_never_reported_as_planned` | PASS |
| 3 | Duplicate resource names | `DuplicateNames.test_duplicate_resource_names_are_rejected` | PASS |
| 4 | Duplicate field names | `DuplicateNames.test_duplicate_field_names_are_rejected` | PASS |
| 5 | Invalid scalar field types | `InvalidTypes.test_invalid_scalar_type_is_rejected` | PASS |
| 6 | Invalid FK target | `Relationships.test_foreign_key_to_unknown_resource_is_rejected` | PASS |
| 7 | Invalid M2M target | `Relationships.test_many_to_many_to_unknown_resource_is_rejected` | PASS |
| 8 | FK cycles | `Relationships.test_foreign_key_cycle_is_rejected` | PASS |
| 9 | Self-referencing FK | `Relationships.test_self_referencing_foreign_key_is_rejected` | PASS |
| 10 | Invalid reverse relation names | — | **NOT COVERED** (limitation, §16) |
| 11 | Invalid `on_delete` | `Relationships.test_invalid_on_delete_is_rejected` | PASS |
| 12 | Invalid choices / defaults | `ChoicesDefaultsAndTypes.test_choices_on_unsupported_type_are_rejected`, `…default_that_does_not_match_the_type_is_rejected` | PASS |
| 13 | Optional field made required | `GenerationPreservesContract.test_optional_decimal_field_is_optional_in_the_model` | **FAIL** (F10) |
| 14 | Required field silently omitted | `…test_required_field_with_default_cannot_lose_required`; conformance `test_missing_field_is_reported` | PASS |
| 15 | Decimal → int/float | `ChoicesDefaultsAndTypes.test_decimal_keeps_its_type`, `GenerationPreservesContract.test_decimal_is_a_decimal_field_with_precision` | PASS (`DecimalField(max_digits, decimal_places)`) |
| 16 | Date/time typing | `test_datetime_and_date_keep_their_types` | PASS (`DateField` vs `DateTimeField`) |
| 17 | Reserved Python/Django names | `ReservedAndUnsafeNames.test_reserved_orm_names_are_rejected` / `…python_keywords_must_not_reach_the_generator` | PASS / **FAIL** (F12) |
| 18 | > 8 resources | `Limits.test_nine_resources_are_rejected` | PASS |
| 19 | > 16 fields | `Limits.test_seventeen_fields_are_rejected` | PASS |
| 20 | Malformed/truncated architect metadata | `ArchitectureBinding.test_truncated_architecture_is_rejected`, `…that_is_not_an_object_is_rejected` | PASS |
| 21 | Architect metadata conflicting with planner | `…may_not_add_a_resource`, `…may_not_omit_a_resource`, `…may_not_add_authentication_surface` | PASS (but name binding is weak, F7) |
| 22 | Planner output missing requirements | `PlanProvenance.test_plan_that_misses_required_resources_is_not_detected` | **FAIL** (F11) |
| 23 | Resource renamed between planning and generation | conformance `test_renamed_resource_app_is_reported` | PASS |
| 24 | Relationship removed during generation | conformance `test_removed_relationship_is_reported` | PASS |

Also verified as PASS: limits enforced through `validate_plan`, field-name snake_case,
unknown relation tokens, relation without target, out-of-scope planner tasks dropped.

Failure details (verbatim excerpts):

```
FAIL: test_typo_in_a_field_key_must_not_silently_change_semantics
AssertionError: DomainContractError not raised          # {"requried": true} accepted
FAIL: test_optional_decimal_field_is_optional_in_the_model
AssertionError: 'null=True' not found in '    amount = models.DecimalField(max_digits=12, decimal_places=2)'
FAIL: test_plan_that_misses_required_resources_is_not_detected
AssertionError: False is not true                       # {"book","author","member","loan"} missing
FAIL: test_python_keywords_must_not_reach_the_generator
AssertionError: DomainContractError not raised          # field named `class`
```

---

## 6. Six-scenario diversity results

Full matrix: [`audit/scenario_matrix.md`](scenario_matrix.md). Deterministic runs used
the production orchestrator with fixture plans (`audit/scenarios.py`) — the planner was
not exercised there; real-planner runs are in §12.

| Scenario | Resources generated | Domain checks | Backend | Runtime | Verdict |
| --- | --- | --- | --- | --- | --- |
| Appointment | customer, service, staff_member, appointment | 27/27 | 5/5 | 56 PASSED | PARTIAL (UI dead, time window unvalidated) |
| Expense | category, payment_method, expense | 23/23 | 5/5 | **FAILED** (date payload) | FAILED |
| Library | author, book, member, loan (M2M) | 26/26 | 5/5 | 55 PASSED | PARTIAL |
| Project & Team | project, team_member, task, task_assignment | 28/28 | 5/5 | 55 PASSED | PARTIAL |
| Learning | course, lesson, student, enrollment | 24/24 | 5/5 | 56 PASSED | PARTIAL |
| Restaurant | category, customer, menu_item, order, order_item | 31/31 | 5/5 | 69 PASSED | PARTIAL |

Domain quality: correct resources, correct types (`DecimalField` for money,
`DateField`/`DateTimeField` split, `IntegerField` for quantities), correct FK targets,
one real M2M (book↔author), reverse `related_name`s, `choices` on status/priority,
`on_delete` honoured. No `completed` residue, no renamed generic resource, no
authentication, no dashboards. **The domains are genuinely distinct** — no two share a
resource set or field list.

Keyword independence: the expense run used a paraphrase ("…log spending…") and planned
`spend_entry`/`spend_type`/`payment_method` instead of `expense`/`category` — different
vocabulary, same domain. The failure mode is not keyword matching.

---

## 7. Business logic results

Only rules that the request or the generated features claim to support were asserted.
Evidence: `audit/logs/business_<scenario>.json`.

| Scenario | Rule | Classification | Result |
| --- | --- | --- | --- |
| Expense | Amount stays Decimal, round-trips without float corruption | required (money) | **PASS** — `1234567.89` stored/returned as `Decimal('1234567.89')`; `0.30` returns `"0.30"` |
| Restaurant | `unit_price` is Decimal | required | **PASS** — `"2.50"` |
| Restaurant | Order total = Σ(quantity × unit_price) | **out of scope** — the request never asks for a total and the plan has no total field | NOT_APPLICABLE (correctly not invented) |
| Appointment | `ends_at` must be after `starts_at` | reasonably implied by "a specific start and end time" | **FAIL** — reversed window accepted (`POST -> 201`) |
| Library | A returned loan must not remain "actively borrowed" | required | **PASS** — state is the `returned_at` timestamp only; no contradictory boolean |
| Library | M2M create/update | required | **PASS** — authors `[3]` then `[4, 3]` |
| Project | Invalid task priority rejected | required (choices exist) | **PASS** — 400 |
| Learning | Invalid enrolment status rejected | required (choices exist) | **PASS** — 400 |
| Inventory | Stock cannot go negative | **not implied** by the stored request ("tracks products with SKU, price and quantity"); no validation exists either way | NOT TESTED (would be an invented requirement) |

---

## 8. Backend / database results

Per scenario: `compileall`, `manage.py check`, `makemigrations --check --dry-run`,
`migrate` (isolated sqlite created by the smoke harness), `manage.py test`.
All five commands returned exit 0 for **all six** projects (30/30). Evidence:
`audit/logs/backend_<scenario>.json`.

The runtime suite additionally exercised, per resource: list, create, retrieve, PATCH,
PUT, delete, delete-verification (404), missing required fields (400), unknown id (404),
FK acceptance and invalid FK rejection (400), M2M create/update, decimal round-trip,
choice rejection, proxy access through Vite. Passing check counts: 56 / — / 55 / 55 /
56 / 69 (expense failed 3 checks, all caused by F3).

What the backend does **not** do: validate business invariants (no appointment window
check), enforce optionality for decimal/int columns (F10), or protect against
Python-keyword field names (F12).

---

## 9. Frontend / integration results

Independent verifier: `audit/verify_frontend.py` → `audit/logs/frontend_all.log`
(78 checks, **71 pass, 7 fail**). Method: `npm install`, `npm run build`, file set per
resource, relative import/named-export resolution, `api.js` URL map vs Django
`config/urls.py`, form coverage of every backend model field, component-role check,
Todo-residue scan.

| Check | Result per scenario |
| --- | --- |
| `npm install` / `npm run build` + `dist/index.html` | PASS in all six |
| Page/component files exist | PASS except restaurant `OrderItemItem.jsx` missing (F7) |
| Imports and exports resolve | PASS in all six (19–22 modules each) |
| `api.js` matches backend routes and helpers | PASS in all six |
| Forms cover backend fields | PASS in all six |
| All pages wired in `App.jsx` | PASS in all six |
| No hardcoded Todo assumptions | PASS in all six (project status `todo` correctly treated as an enum) |
| **Component roles match names** | **FAIL in all six** (F1) |

Browser runtime check (`audit/logs/ui_runtime_check.md`, classification: runtime,
real Chromium): Django + Vite on free ports, two customers seeded through the API,
proxy returned 200, page loaded — and rendered **only the nav**, with

```
TypeError: Cannot read properties of undefined (reading 'name')
    at CustomerList (…/src/components/CustomerList.jsx:22:49)
```

Document title was `Todo App` (F14). Visual polish was not assessed beyond this
functional check.

---

## 10. Plan-to-output conformance results

Traced path and what is actually validated:

| Stage | Input → output | Validation | Can data be lost? |
| --- | --- | --- | --- |
| User request → Planner (`agents/manager.py`) | free text → `resources[]` + tasks | schema/types only; no coverage check against the request | **Yes** — a thin plan is accepted (F11) |
| Planner → `validate_plan` (`core/project_contract.py`) | plan → plan + provenance | resource/field schema, limits | typos in field keys ignored (F9) |
| Architect (`agents/architecture.py`) → `bind_architecture` (`core/domain.py:386`) | contract + apps/pages/components | exact app set; pages/components by **substring** | **Yes** — component theft/duplication (F7) |
| Contract → domain generators | `ResourceSpec` list | generator is contract-driven | roles swapped at write time (F1) |
| Generators → FileWriter | content + path | path prefix + blocked list; JSON syntax | **writes to filesystem root** for `Path` input (F4) |
| Domain validator | generated tree vs contract | fields, Django field classes, FK targets, choices, helpers, pages, App wiring, unrequested-field scan | extra frontend identifiers not checked (F8); `completed` false positive (F2) |
| Smoke | generated tree vs itself | CRUD, FK, M2M, decimal, proxy | no rendering; date false negative (F3) |
| Final result | — | static + conformance + runtime | READY requires all three; failure paths returned non-zero in every injected case |

**Answer to the key question:** conformance is checked **against the Planner's contract,
not against the original request**. A plan that silently drops `book`, `author`,
`member`, `loan` from a library request produces a perfectly "conformant" small app
(`FAIL: test_plan_that_misses_required_resources_is_not_detected`). The retry prompt in
`agents/manager.py` asks for more entities, but nothing verifies the answer.

Deliberate mismatch fixtures that were correctly caught: missing resource, renamed
resource, missing field, removed relationship, missing frontend page, missing API
helper, App shell ignoring a page, extra unrequested backend field, missing export.
Caught incorrectly: a frontend field the backend lacks (F8).

---

## 11. Reliability / failure-recovery results

`audit/logs/reliability_tests.log`: `Ran 25 tests … FAILED (failures=2, errors=1)`.
All provider failures are mocked; no real quota was consumed.

| Required scenario | Result |
| --- | --- |
| Provider timeout | NOT RUN explicitly (router catches generic exceptions; no timeout fixture) — limitation |
| Provider rate limit (429) | PASS — falls over to the second provider |
| Provider 5xx | PASS — falls over |
| Invalid model name | NOT RUN explicitly (same generic path) — limitation |
| Malformed JSON | PASS — parser does not crash, plan rejected |
| Truncated LLM response | PASS — truncated JSX rejected, empty response not written |
| Empty response | PASS — not accepted; providers exhausted → bounded error |
| Wrong response schema | PASS — invalid plan retried once, then bounded failure |
| Invalid project name | PASS — rejected, nothing written |
| File writer failure | **FAIL** — `Path` input escapes to `C:\backend` (F4) |
| `npm install` failure | NOT RUN — limitation |
| `npm run build` failure | NOT RUN explicitly; covered indirectly by "validation failure ends the pipeline without success" |
| Django migration failure | NOT RUN explicitly; `MIGRATION_ERROR` is classified as non-repairable |
| Runtime server startup failure | PASS — runtime failure never reports READY |
| Port already in use | PASS (observed live: `Smoke: port 41001 is busy, retrying with another port.`) |
| Smoke test timeout | NOT RUN — limitation |
| Repair agent returns another invalid result | PASS — empty repair stops the loop after one attempt |
| Repeated identical failure | PASS — identical error seen twice stops the strategy; identical runtime failure not retried |

Cross-cutting verifications: no false READY in any injected failure (all printed
`Project generation did NOT complete successfully`); no infinite loops (bounded by
`MAX_REPAIRS_PER_STAGE` and a failure signature set); cleanup touched only generated
artifacts (`test_cleanup_only_removes_generated_artifacts` PASS); pre-existing outputs
were untouched; exception messages identify the *stage* only partially — a provider
outage surfaces as an uncaught `RuntimeError`, not a stage-classified failure (F5).

Live failures observed during real runs (not injected): provider outage (library run,
F5) and the `completed` gate (restaurant run, F2). Both ended exit 1; neither produced
a false READY.

---

## 12. Fresh real-LLM acceptance results

Four runs through `Orchestrator.build_project` (no hand-built contracts):
`audit/run_llm.py`; raw artifacts in `audit/llm_runs.json`; logs `audit/logs/llm_*.log`.
Provider: Groq `openai/gpt-oss-20b`, fallback Gemini `gemma-4-26b-a4b-it`.
Unique output roots: `audit/generated_outputs/llm_<scenario>/` (nothing overwritten).

| Scenario | Wording | Planner resources | Pipeline | Exit | Seconds | Domain | Failure |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Expense | paraphrase | spend_entry, spend_type, payment_method | PASSED | 0 | 102.1 | 9/11* | — |
| Library | paraphrase | — (planner crashed) | FAILED | 1 | 40.1 | 0/0 | invalid `publication_year` default → retry → Groq empty + Gemini 500 → RuntimeError (F5) |
| Restaurant | canonical | category, menu_item, customer, order, order_item | FAILED | 1 | 68.8 | 15/26 | backend aborted by `completed` (F2) |
| Appointment | canonical | appointment, service, staff_member, customer | PASSED | 0 | 121.5 | 27/27 | — |

\* Two audit expectations are keyed to canonical names (`category`, `expense`); the
paraphrased planner legitimately chose `spend_type`/`spend_entry`. Everything planned
was generated. This is a limitation of the audit's expectation table, not a defect.

Token usage: not exposed by the providers in this configuration, so it is not reported
(latency is). Retries: one planner retry (library, invalid default), one provider
fallback attempt (library, failed). The restaurant and appointment runs are fresh and
independent of the four runs claimed in `DOMAIN_UPGRADE_REPORT.md`.

---

## 13. Scorecard (0–100, evidence-based)

| Dimension | Score | Evidence |
| --- | --- | --- |
| Domain modeling accuracy | **78** | 6/6 new domains with correct resources/types/relations (§6); deductions: architecture component collision (F7), thin plans accepted (F11), typo'd keys (F9) |
| Planner requirement preservation | **45** | conformance never compares request ↔ plan (F11); out-of-scope task filtering works; paraphrase vocabulary drift is healthy but unverified against the request |
| Architecture binding | **40** | substring matching produces duplicate components and a missing file (`OrderItemItem.jsx`); rejects added/omitted resources correctly |
| Backend correctness | **88** | 30/30 Django commands, CRUD/FK/M2M/decimal/choices all pass; required `date` fails runtime (F3); optional decimal/int (F10); keyword names (F12) |
| Frontend correctness | **15** | `npm` builds pass, files/helpers exist, but every resource page crashes at runtime (F1, browser evidence) |
| Database relationships | **85** | FK targets, `on_delete`, reverse relations, M2M add/update verified; optionality wrong for decimal/int; no DB-level invariants |
| Business logic correctness | **55** | Decimal precision and choice validation pass; reversed appointment window accepted (F13); totals correctly out of scope |
| Runtime integration | **35** | Harness counts scale (56–69 checks) but assert only `index.html` + API; date false negative; repair mutates generated code (F3) |
| Failure recovery | **50** | never false-READY, bounded loops, cleanup scoped; provider crash (F5), file-writer escape (F4), duplicate error class (F6) |
| Generalization beyond known scenarios | **62** | 6 distinct domains modelled + 2 real-LLM successes on unseen wordings; real-LLM restaurant blocked by a vocabulary check, library planner unstable |

No aggregate score is given: a critical failure in frontend correctness cannot be
averaged away.

Outcome definitions applied per scenario: **READY** = required domain + plan
conformance + backend/frontend + runtime all pass; **PARTIAL** = generated with
non-critical gaps; **FAILED** = core requirement/runtime incorrect.

Deterministic scenarios: 0 READY, 5 PARTIAL, 1 FAILED.
Real-LLM runs: 2 PARTIAL (pipeline success, but frontend blank and canonical-name
expectations partially unmet), 2 FAILED. **No scenario in this audit reaches READY.**

---

## 14. Critical and high-severity defects

| ID | Severity | Summary |
| --- | --- | --- |
| F1 | Critical | `XList`/`XItem` roles swapped; every multi-resource page renders blank (`agents/domain_generator.py:543-545`) |
| F2 | Critical | `completed` enum value rejected as an unrequested Todo field (`agents/domain_validator.py:223-234`) |
| F3 | High | Smoke sends ISO datetime for `DateField`; required dates always fail; repair mutates generated `views.py` (`core/smoke.py:44-45,114`) |
| F4 | High | `FileWriterAgent` writes to the filesystem root for `Path` input (`agents/file_writer.py`) |
| F5 | High | Provider outage escapes `build_project` as `RuntimeError` (`core/orchestrator.py:207-208`) |
| F6 | High | Two distinct `ArchitectureContractError` classes (`core/domain.py`, `core/project_contract.py`) |

Medium/low (F7–F15) and full evidence: [`audit/failure_catalog.md`](failure_catalog.md).

---

## 15. Reproduction instructions

```bash
# F1 — swapped component roles (no LLM, ~5 s)
venv/Scripts/python.exe audit/repro_frontend_naming.py
# expect: every XList.jsx props=(item,…), every XItem.jsx props=(items,…)

# F1 — rendered proof
cd "audit/generated_outputs/appointment/output/Audit Appointment Booking/backend"
.../venv/Scripts/python.exe manage.py runserver 127.0.0.1:8000 --noreload &
cd ../frontend && npm run dev -- --port 5199
# open http://localhost:5199 → blank page; console: TypeError: … reading 'name' at CustomerList

# F2 — completed gate (real LLM, ~1 min)
venv/Scripts/python.exe audit/run_llm.py restaurant canonical

# F3 — required date field (deterministic, ~4 min)
venv/Scripts/python.exe audit/run_scenario.py expense

# F4 — file writer escape (unit, ~1 s)
venv/Scripts/python.exe -m unittest audit.tests.reliability_tests.FileWriterSafetyTests.test_valid_generated_path_is_written_inside_the_workspace -v
# note: this writes C:\backend\apps\x\models.py; remove it afterwards (rm -rf /c/backend)

# F7 — architecture component collision (~1 s)
venv/Scripts/python.exe audit/repro_architecture_component_binding.py

# full suites
venv/Scripts/python.exe -m unittest audit.tests.adversarial_contract_tests -v
venv/Scripts/python.exe -m unittest audit.tests.conformance_mismatch_tests -v
venv/Scripts/python.exe -m unittest audit.tests.reliability_tests -v
venv/Scripts/python.exe audit/verify_frontend.py
venv/Scripts/python.exe audit/aggregate.py
```

---

## 16. Remaining limitations of this audit

1. **No re-execution of the four claimed acceptance runs.** They were assessed by
   re-inspecting their stored artifacts (static). Four *new* real-LLM runs were executed
   instead; results differ from the report.
2. `npm install`/`npm run build`/migration/smoke-timeout **failure injection** was not
   performed; those rows are marked NOT RUN rather than passed.
3. Reverse-relation (`related_name`) names are not adversarially tested; only invalid
   FK/M2M targets, cycles, self-FK and `on_delete`.
4. Business rules are asserted through the HTTP API; no database-level constraint audit
   (indexes, uniqueness, `CheckConstraint`) was performed.
5. Visual/UX quality was **not** assessed — the browser check only established that the
   page renders and lists records.
6. `npm` builds were verified for the six deterministic projects, not for the four
   `acceptance2` projects (their `dist` artifacts already exist).
7. Token accounting for the real-LLM runs is unavailable from the providers here.
8. Deterministic scenario plans are audit fixtures; §6 therefore measures the
   contract→generator→validator→runtime chain, while §12 measures planner quality.

---

## 17. Final recommendation

**NOT READY.**

The domain-contract upgrade is real and substantial: multi-resource contracts validate,
the deterministic backend is genuinely domain-driven, the API/runtime verification is
much stronger than a flat Todo check, and six unseen domains were modelled correctly.
But two defects invalidate the two things the report certifies as PASSED:

* the generated **frontends do not render** (F1), and
* the **conformance gate rejects a legitimate enum value** (F2), which is why a real
  restaurant run failed outright.

Recommended blocking fixes, in order (not applied here — awaiting approval):

1. Correct the `component_names` unpacking in `agents/domain_generator.py:543-545` and
   add a component-role assertion to `test_domain.py` and to the runtime gate.
2. Make `_reject_unrequested_fields` structural (model/serializer fields), never a
   word scan over source.
3. Change architecture binding from substring matching to exact/derived names and
   reject duplicate component names.
4. Treat `DateField` as a date kind in `core/smoke.py`; never "repair" a harness error
   inside generated app code.
5. Remove the `Path.root` branch in `FileWriterAgent`; validate containment only.
6. Catch provider/router errors in `build_project` and return a classified failure.
7. Deduplicate `ArchitectureContractError`; add request↔plan coverage checking.

After fixes 1–3, re-run the six deterministic scenarios **and** four real-LLM runs, add
a render assertion (React test or DOM smoke) to the integration gate, and only then
re-claim READY.
