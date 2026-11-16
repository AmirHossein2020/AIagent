# F18 Test Report

Date: 2026-11-14. All commands were run from the repository root with
`venv/Scripts/python.exe`; `set -o pipefail` was used so a failing check could not be
hidden by a filter.

## Automated suites

| Suite | Command | Result |
| --- | --- | --- |
| Field runtime / generator contract (F18) | `python -m unittest f18_audit.tests.test_field_runtime` | **21 passed** (2.2 s) |
| Remediation regression | `python -m unittest discover -s remediation/tests -t .` | **69 passed, 1 skipped** (112 s) |
| Root suite (`test_domain`, `test_smoke`, `test_scaffold`, `test_reliability`, `test_router`) | `python -m unittest test_domain test_smoke test_scaffold test_reliability test_router` | **82 passed** (90 s) |

Total: **172 tests**, 0 failures. The single skip is
`test_symlink_escape_is_rejected`: the sandbox cannot create symlinks.

### What `f18_audit/tests/test_field_runtime.py` covers

- `fieldValues.js`: datetime instants round-trip in every timezone, payload
  normalisation (blank optional numbers become `null`, decimals keep their digits),
  label resolution and field-scoped error extraction.
- Shell: a shell with no navigation control is rejected, one with a navigation
  control is kept, a shell that renders every page at once is kept, a shell missing a
  page is rejected, and the deterministic shell is reachable for every resource.
- Backend: integer choices are emitted as integer keys in both the model and the
  migration, the generated test posts a valid choice, and the generated backend tests
  pass (`manage.py test`).
- Frontend contract: create form and inline editor share one renderer, the schema
  carries every field and relation, no raw id relationship inputs remain, relation
  options come from the related API, submit is locked synchronously, the form resets
  relations after create, field errors are not duplicated, the list reports loading
  state and paginates, and the controller adopts the server order.

### Changes made to keep the suites honest

Three remediation tests asserted the pre-F18 shape of the generated code and were
updated to the contract the generator now produces, without weakening them:

- `test_component_roles.py` asserted `items.map` in every list; the list now pages the
  incoming records, so it asserts `items.slice(` plus `visible.map((item) =>`, i.e.
  every record still reaches the row component.
- `test_generated_frontend_bindings.py` asserted per-field `setX(event.target.value)`
  calls; it now asserts the typed metadata in `fieldSchema.js`, the event-reading
  `FieldControl` handlers, the conversions in `fieldValues.js` (`Number(text)`,
  `raw === true`) and that the form submits through `toPayload`.
- `test_plan_conformance.py` dropped `price` from the form file; it now drops it from
  `fieldSchema.js`, which is where a field is declared.

Fixing the third one exposed a real validator gap: the field-reference check used a
substring test, so `unit_price` satisfied `price` and the dropped field was not
reported. `agents/domain_validator.py` now matches whole `name: "<field>"` entries in
the shared metadata. All five deterministic domains still regenerate with
`DOMAIN CHECK ... OK` after the stricter check.

## Deterministic domains

Generated from the F17 plans with the real generators, source only (no `npm install`),
then validated:

| Domain | Resources | Conformance |
| --- | --- | --- |
| restaurant | category, menu_item, customer, order, order_item | OK |
| inventory | product, supplier, stock_movement | OK |
| appointment | customer, service, staff_member, appointment | OK |
| expense | category, payment_method, expense | OK |
| library | author, book, member, loan | OK |

`f18_audit/outputs/<domain>/scenario_trace.json` holds the request, plan, project name
and the (empty) contract-error list for each.

## Real-LLM applications

Two fresh requests were planned and generated through the normal pipeline
(`audit/run_llm.py`), not through the deterministic path:

| Scenario | Project | Resources | Pipeline | Time | Build |
| --- | --- | --- | --- | --- | --- |
| `project` | Project Management System | project, task, team_member, assignment | success | 58.8 s | `frontend/dist` produced |
| `learning` | Learning Management System | course, lesson, student, enrolment | success | 82.0 s | `frontend/dist` produced |

Both traces are in `f18_audit/llm_project/llm_trace.json` and
`f18_audit/llm_learning/llm_trace.json` (planner output, architecture,
`pipeline_success`, elapsed seconds). The learning request is the one that exposed the
App shell defect: the model produced a shell that held an `active` resource but had no
control that changed it, so three of the four pages were unreachable in the browser
even though the build and the validator both passed. After adding the shell check to
`core/orchestrator.py`, the app was regenerated and the shell renders every page.

## Browser verification

- **library** (deterministic): installed, backend and Vite dev server served together,
  and the app was driven in the browser — every page reachable, create/edit/delete on
  records, relation selects populated from the related endpoint, choice selects
  listing their options, list pagination, and no console errors from the app.
- **Project Management System** and **Learning Management System** (real LLM): built,
  served with their Django API, and opened in the browser. Page navigation, the create
  form (including the priority/status choice selects and the relation selects) and
  record create/update/delete were exercised.

The browser runs are recorded as observations, not as an automated gate: they are not
re-runnable offline, and the screenshots taken during the audit were not kept in the
repository.

## Limitations

- Only one deterministic domain (library) was installed and driven in the browser:
  five `node_modules` trees do not fit on the working disk (`OSError: [Errno 28] No
  space left on device` during the batch). The other four were validated at the
  conformance level shown above.
- The browser checks depend on a running Django backend on port 8000 and Vite on 5173;
  they were run manually and are not part of the automated suites.
- `remediation/tests` still asserts the internal text of generated components in a few
  places, so a deliberate change to the shared renderer will require updating those
  expectations again.
