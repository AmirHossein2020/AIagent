# Scenario Matrix — six new domains (independent audit)

All runs below used the **normal production orchestration path**
(`core.orchestrator.Orchestrator.build_project`) with a fixed planner plan
(`audit/scenarios.py`) injected through `audit/run_scenario.py` — i.e. the
deterministic generator/validator/smoke path, **not** direct generator calls.
Real-provider runs (`audit/run_llm.py`) let the actual planner infer the domain.

Legend: `domain` = passed/total checks in `audit/verify_domain.py`
(app names, fields, types, relations, pages, API paths, leftovers);
`runtime` = number of passing checks in the integration suite
(`Integration result: PASSED (n checks)`); `backend` = the five Django
commands (compileall, check, makemigrations --check, migrate, test);
`frontend` = independent checks from `audit/verify_frontend.py`.

## A. Deterministic end-to-end runs (fixture plan → full pipeline → runtime)

| Scenario | Resources actually generated | Domain | Backend | Frontend checks | Runtime | Business rules | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Appointment Booking | customer, service, staff_member, appointment (3 FK, datetime window, status) | 27/27 | 5/5 exit 0 | builds; UI broken (see F1) | 56 PASSED | 1 PASS, 1 FAIL (reversed window accepted) | PARTIAL |
| Expense Management | category, payment_method, expense (Decimal, **date**, 2 FK) | 23/23 | 5/5 exit 0 | builds; UI broken | **FAILED** (date payload rejected) | 2 PASS (Decimal preserved) | **FAILED** |
| Library Management | author, book, member, loan (M2M book↔author, 2 FK, dates) | 26/26 | 5/5 exit 0 | builds; UI broken | 55 PASSED | 3 PASS (M2M, returned state) | PARTIAL |
| Project & Team Management | project, team_member, task, task_assignment (3 FK, priority/status choices) | 28/28 | 5/5 exit 0 | builds; UI broken | 55 PASSED | 3 PASS (choice validation) | PARTIAL |
| Learning Management | course, lesson, student, enrollment (2 FK, status choices) | 24/24 | 5/5 exit 0 | builds; UI broken | 56 PASSED | 2 PASS (choice validation) | PARTIAL |
| Restaurant Ordering | category, customer, menu_item, order, order_item (4 FK, quantity, unit_price) | 31/31 | 5/5 exit 0 | builds; UI broken (F1) | 69 PASSED | 2 PASS, 1 NOT_APPLICABLE (no total requested) | PARTIAL |

Notes:
* The deterministic runs needed `audit/shims.py` (audit-only, production code
  untouched) because a legitimate `status` choice value `"completed"` aborts the
  backend stage (defect F2). Every scenario above contains such a choice.
* Expense is the only scenario with a **required** `date` field. It is the only
  one whose runtime integration failed (defect F3).
* The domain model itself was appropriate in all six cases: no Todo leftovers,
  no generic renamed resource, no unrequested auth, correct Decimal/date/datetime
  typing, correct FK/M2M targets.

## B. Real provider runs (`audit/run_llm.py`, Groq → Gemini chain)

| Scenario | Prompt wording | Planner resources | Pipeline | Domain | Seconds | Failure |
| --- | --- | --- | --- | --- | --- | --- |
| Expense Management | paraphrase ("Build me a Django plus React tool to log spending…") | spend_entry, spend_type, payment_method | **PASSED** | 9/11* | 102.1 | — |
| Library Management | paraphrase ("…titles, writers, borrowers, lending records") | *none* (planner crash) | FAILED | 0/0 | 40.1 | planner output invalid, retry hit Groq empty + Gemini 500 → RuntimeError (F5) |
| Restaurant Ordering | canonical | category, menu_item, customer, order, order_item | FAILED | 15/26 | 68.8 | backend stage aborted by `completed` false positive (F2) |
| Appointment Booking | canonical | appointment, service, staff_member, customer | **PASSED** | 27/27 | 121.5 | — |

\* The two "failures" are audit expectations written against canonical names
(`category`, `expense`): the paraphrased run legitimately named its resources
`spend_type`/`spend_entry`. Everything that was planned was generated — this is
evidence the system does **not** depend on exact keywords, and a limitation of
the audit's canonical-name expectation table.

Provider/model used: Groq `openai/gpt-oss-20b` (primary), Gemini
`gemma-4-26b-a4b-it` (fallback). Raw planner/architect output, contract and file
tree are in `audit/llm_runs.json`; logs in `audit/logs/llm_*.log`.

## C. Keyword-dependence check

The paraphrase runs produced different resource names (`spend_entry` vs
`expense`, `title/writer/borrower/lending` nouns in the failed library plan)
while still modelling the requested domain. The pipeline does not require the
canonical nouns, but the library paraphrase also shows the planner is the least
robust stage: an invalid `publication_year` default was correctly rejected, and
the *retry* then lost the provider entirely.

## D. Distinctness verdict

Six distinct graphs, 4–5 resources each, 14–19 fields, 0–4 FKs, one M2M — no two
share a resource set or field list. Domains are genuinely distinct from
Todo/Notes/Shopping/Inventory and from each other.
