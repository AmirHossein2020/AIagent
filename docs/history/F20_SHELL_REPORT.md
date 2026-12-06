# F20 — LLM Frontend Shell Compliance Report

## Verdict: **READY for this shell capability**

A fresh, real-provider generation of both scenarios now renders the shared
`main.app` + `nav.tabs` shell, exactly one page at a time, with the active tab
marked `aria-current="page"`, and both pass every F19 navigation case in a real
Chromium window. The five deterministic domains were regenerated and pass with
the same, stricter navigation cases; the F18 artifacts still behave exactly as
they did before (the only difference is the two new active-tab cases, which they
fail because they predate the contract).

| Evidence | Result |
|---|---|
| Fresh real-LLM applications (2) | `Team Project Management`, `Learning Management System` — pipeline success, static validation passed (backend + frontend) |
| F19 browser suite on the 7 fresh projects | **487 PASS, 0 FAIL, 16 SKIP, 0 ERROR**, 0 console/network errors |
| F20 unit tests (`test_f20_shell`) | **31 passed** |
| Existing suites | root 82 OK, remediation 69 OK (1 skip), F18 field runtime 21 OK |
| Fallbacks triggered in the two fresh runs | **0** (`Falling back` / `kept the deterministic scaffold` / `Generation failed safely` never appear) |

---

## 1. Root cause analysis

Three separate mechanisms, and each one alone would have been enough:

1. **The shell was a model task.** `PlannerAgent.create_blueprint` scheduled
   exactly one frontend generation task, `frontend/src/App.jsx`, so the global
   shell — the one file that decides whether every page is reachable — was the
   *only* thing a model wrote in a domain project. `FrontendGeneratorAgent` then
   handed it a prompt whose example rendered **one** page
   (`<main className="app"><h1>…` with a single page) while declaring
   `const [active, setActive] = useState(...)`. That is precisely the shape
   `llm:project` produced: an `active` state that is never read, every page
   rendered at once, no tab row. `llm:learning` went further and invented a
   second shell (`<div className="app">`, `<nav className="nav">`).
2. **The post-generation guard tested reachability, not structure.** The
   orchestrator replaced a model shell only when `app_reaches_every_page(...)`
   failed, and that predicate returned `True` for a shell that renders every
   page in one column ("nothing is hidden") and `True` for a single-resource
   project regardless of its markup. So stacking was an accepted shell.
3. **Static validation accepted style as structure.** `check_app_shell` required
   `./App.css`, an `<h1>` and `role="alert"` — and it only ran for
   *frontend-only* target sets, so a full-stack project never reached it. Both
   broken applications satisfied it, which is why F18 reported them as valid and
   F19 had to find the defect in a browser.

The prompt alone was never going to be sufficient: the model's output is
non-deterministic, and the pipeline had no authority over the shell file.

## 2. Files changed, and why

| File | Change | Reason |
|---|---|---|
| `agents/frontend_shell.py` *(new)* | Single statement of the shell contract (`SHELL_CONTRACT`), the static detector (`canonical_shell_errors`, `tab_state`), the page-copy contract (`app_config_errors`, `default_app_config`) | One definition of "canonical", imported by the generator, the validator and the orchestrator, so the three can never disagree |
| `agents/frontend_runtime.py` | `app_source` rewritten: `main.app` root, `nav.tabs` + `aria-label`, one `aria-current="page"` tab per resource, one gated page per resource, page copy from `appConfig.js` | This is the only shell implementation in the project; it had no active-tab state and no accessibility marker |
| `agents/domain_generator.py` | Writes a default `src/appConfig.js`; `.tab--active, .tab[aria-current="page"]` CSS | The shell reads model-authored copy, so the scaffold must always provide a valid file; the ARIA state must be styled like the class state |
| `agents/planner.py` | No `App.jsx` task. A domain project schedules one bounded task: `frontend/src/appConfig.js` (page labels + subtitle). The single-resource template path keeps its own task | The shell stops being model-authored; the model keeps a real frontend artifact that cannot break navigation |
| `agents/frontend_generator.py` | `appConfig.js` file contract (exact exports, keys, no imports, no React); `App.jsx` for a multi-resource domain returns the deterministic shell without calling a model | A second shell can no longer be produced by any caller, including a stale task list |
| `agents/validator.py` | `check_app_shell(..., contract=)` enforces the canonical shell and the page-copy contract for multi-resource projects, and now runs for **every** frontend target set; single-resource scaffolding keeps the legacy checks | A styled, alert-bearing, `active`-carrying shell must not pass |
| `core/orchestrator.py` | `shell_replacement_reason()` replaces any non-canonical multi-resource shell; a repair targeting `App.jsx` is answered with the deterministic shell instead of a model rewrite; contract repairs can target `appConfig.js` | Enforcement cannot live in a prompt; model repair of the shell is exactly what F20 forbids |
| `test_f20_shell.py` *(new)* | 31 tests: structure, violations, policy, static validator, ownership, page copy | F20 §5 regression tests |
| `f19_browser/browser.py` | `ACTIVE_TAB_BUTTONS`, `active_tabs()` | Read the application's own `aria-current` state |
| `f19_browser/scenarios.py` | Three navigation cases: exactly one visible page, active tab marked current, clicking a tab swaps the page **and** the current tab | F19 could not see the two defects it later reported in full |
| `f19_browser/contracts.py` | Discovers `f20:<domain>` and `llm:f20-*` projects | Fresh evidence keeps its own labels; F18 artifacts are never rewritten |
| `f19_browser/run.py` | `--results-dir`, `--artifacts-dir` | F20 runs write their own results instead of overwriting F19's |
| `f20_audit/` *(new)* | `run_deterministic.py`, `run_llm_shell.py`, isolated generated projects, results, artifacts, logs | F20 §6/§8: fresh projects in their own directories, no F18/F19 artifact touched |

`app_reaches_every_page` is unchanged and still answers reachability only; the
F18 tests for it are untouched.

## 3. The canonical shell contract

Stated once in `agents/frontend_shell.py`:

1. a single `<main className="app">` root;
2. `<nav className="tabs" aria-label="Sections">` with one `<button type="button">` per resource;
3. one page rendered at a time, each gated by `active === "<resource>"`;
4. every tab switching the page with `onClick={() => setActive("<resource>")}`;
5. the active tab marked `className="tab tab--active"` **and** `aria-current="page"`, and nothing else marked current;
6. `<h1>` inside the shared header, `./App.css` imported, `.tabs` / `.tab` / `.tab--active` styles;
7. request failures in a `role="alert"` element;
8. generated pages used with their F18 props (`items`, `onCreate`, `onUpdate`, `onDelete`, `onToggle`) and the F18 field controls, loading states and CRUD controller left untouched.

The model's frontend surface is now one file, and it is presentation only:

```js
export const APP_SUBTITLE = "Manage projects, tasks, team members, and assignments in a collaborative environment.";
export const PAGE_LABELS = { project: "Projects", task: "Tasks", team_member: "Team Members", assignment: "Assignments" };
```

Every value has a generated fallback (`PAGE_LABELS[name] ?? "…"`), the file is
written by the scaffold before any model runs, and the validator requires a label
for every resource — so a model that omits copy is reported, not silently hidden.

## 4. Validation results

### Static (unit)

```
venv/Scripts/python.exe -m unittest test_f20_shell        → Ran 31 tests … OK
venv/Scripts/python.exe -m unittest f18_audit.tests.test_field_runtime → Ran 21 tests … OK
venv/Scripts/python.exe -m unittest discover -s remediation/tests -t . → Ran 69 tests … OK (skipped=1)
venv/Scripts/python.exe -m unittest test_domain test_smoke test_scaffold test_reliability test_router → Ran 82 tests … OK
```

The F20 tests cover: canonical structure; one tab/page/`aria-current` per
resource; every page gated; F18 page props, CRUD controller, error surface and
boolean toggle preserved; `div.app` rejected; `nav.nav` rejected; every page at
once rejected; unused `active` rejected; missing page rejected; a styled shell
with `App.css` + `<h1>` + `alert` + unused `active` rejected; the replacement
policy; the static validator (canonical passes, stacked fails, `div` root fails,
page copy missing a resource fails, single-resource scaffold unchanged); the
generator never calling a model for `App.jsx`; the planner scheduling the page
copy instead of the shell.

Two assertions in `f18_audit/tests/test_field_runtime.py` still hold unchanged —
`app_reaches_every_page` is a reachability predicate and stacking does reach every
page — while the *policy* diverges from it deliberately, and `test_f20_shell`
asserts the divergence. No existing assertion was weakened.

### Browser (authoritative)

`python -m f19_browser.run --domains f20:restaurant f20:inventory f20:appointment f20:expense f20:library llm:f20-project llm:f20-learning --results-dir f20_audit/browser_results --artifacts-dir f20_audit/browser_artifacts`

| Project | Verdict | PASS | FAIL | SKIP | Navigation cases | Console/network errors |
|---|---|---|---|---|---|---|
| f20:restaurant | PASS (with skips) | 77 | 0 | 2 | 23 | 0 |
| f20:inventory | PASS (with skips) | 64 | 0 | 1 | 17 | 0 |
| f20:appointment | PASS (with skips) | 77 | 0 | 2 | 20 | 0 |
| f20:expense | PASS (with skips) | 59 | 0 | 4 | 17 | 0 |
| f20:library | PASS (with skips) | 77 | 0 | 1 | 20 | 0 |
| llm:f20-project | PASS (with skips) | 71 | 0 | 2 | 20 | 0 |
| llm:f20-learning | PASS (with skips) | 62 | 0 | 4 | 20 | 0 |
| **total** | | **487** | **0** | **16** | | **0** |

Every project, including both real-LLM ones, records:

```
PASS the shell uses the shared main.app root element        -> main.app
PASS the shell offers one navigation control per resource   -> 4 controls: ['Projects','Tasks','Team_members','Assignments']
PASS exactly one resource page is visible at a time         -> 1 visible: ['Project']
PASS the active tab is marked as the current page           -> 1 marked: ['Projects']
PASS clicking a tab swaps the visible page and the current tab -> visible=['Task'], current=['Tasks']
```

(That output is the real-LLM project application; the learning application
reports `['Courses','Lessons','Students','Enrolments']` and swaps to
`visible=['Lesson'], current=['Lessons']`.)

No case failed, so no failure screenshots exist for this run; results and
per-case evidence are in `f20_audit/browser_results/`.

## 5. Fresh real-LLM generation

Two new applications, generated through the production orchestration path
(`audit/run_llm.py` via `f20_audit/run_llm_shell.py`), in their own directories.
The F18 applications were not touched or reused.

| Scenario | Project | Resources | Pipeline | Static validation | Model page copy |
|---|---|---|---|---|---|
| project | Team Project Management | project, task, team_member, assignment (4 resources, 14 fields) | success | backend + frontend passed | `"Manage projects, tasks, team members, and assignments in a collaborative environment."` — kept |
| learning | Learning Management System | course, lesson, student, enrolment (4 resources, 11 fields) | success | backend + frontend passed | `"Manage courses, lessons, students, and enrolments in a learning environment."` — kept |

Both runs show `Planned generation tasks: 1` (the page copy), no scaffold
fallback, and the model-authored labels survived validation unchanged. The
browser suite above is the proof that the rendered shell navigates.

One honesty note: the first attempt at the project scenario was rejected by the
planner — the model's plan omitted the `assignment` resource named in the
request (`Planner plan does not cover entities named in the request`) — and the
retry succeeded. That is planner variance, unrelated to the shell, and the
pipeline rejected it rather than shipping an incomplete domain.

## 6. F19 regression across the five deterministic domains

The five domains were regenerated from the same fixtures into
`f20_audit/deterministic/<domain>/` (F18's projects were not modified) and run
through the updated F19 scenarios. For comparison, the untouched F18 artifacts
were also run through the *same* scenarios:

| Domain | F18 artifact (before) | Regenerated with F20 shell (after) |
|---|---|---|
| restaurant | 75 PASS / 2 FAIL | **77 PASS / 0 FAIL** |
| inventory | 62 PASS / 2 FAIL | **64 PASS / 0 FAIL** |
| appointment | 75 PASS / 2 FAIL | **77 PASS / 0 FAIL** |
| expense | 57 PASS / 2 FAIL | **59 PASS / 0 FAIL** |
| library | 75 PASS / 2 FAIL | **77 PASS / 0 FAIL** |

The two failures on the old artifacts are exactly the two new cases
(`the active tab is marked as the current page`,
`clicking a tab swaps the visible page and the current tab`), with
`0 marked: []` as the actual value — the F18 shell had no `aria-current`. Every
other case, including page switching, data, relations, datetime, reliability and
responsive behaviour, is identical before and after, so the new shell is a
strict addition and not a behavioural regression.

## 7. Remaining limitations

* **The model no longer writes JSX for domain projects.** Its frontend artifact
  is the page copy. F18's "real-LLM application" evidence included a
  model-authored `App.jsx`; that is gone by design, because one shell
  implementation was the requirement. The plan, the resources and the fields are
  still the model's, and the pipeline still calls the real provider.
* **The single-resource template path is unchanged**: a frontend-only project
  keeps its composed `App.jsx` and is exempt from the tab contract (it has one
  page and cannot hide another). That path is not covered by the new browser
  cases.
* **Tab labels can read oddly**: they default to `plural_name(model).capitalize()`
  (`Team_members`, `Menu_items`) unless the model supplies nicer copy, as the two
  fresh apps do. Cosmetic; not part of the contract.
* **No accessibility audit.** `aria-current`, `aria-label` and role usage are
  asserted; contrast, focus order and screen-reader behaviour are not.
* **Static detection is a guard, not proof.** `canonical_shell_errors` matches
  the generated markup; it cannot prove a click switches a page. The F19
  browser cases remain the authority, as F20 §4 requires.
* **The F19 gate is still not part of READY.** No READY criterion, validator
  contract or pipeline stage was changed by F20.

## 8. Exact commands

```bash
# regenerate the five deterministic domains with the F20 shell
venv/Scripts/python.exe f20_audit/run_deterministic.py

# generate the two fresh real-LLM applications (real providers)
venv/Scripts/python.exe f20_audit/run_llm_shell.py

# browser-verify the 7 fresh projects (authoritative)
venv/Scripts/python.exe -m f19_browser.run \
  --domains f20:restaurant f20:inventory f20:appointment f20:expense f20:library \
            llm:f20-project llm:f20-learning \
  --results-dir f20_audit/browser_results --artifacts-dir f20_audit/browser_artifacts

# compare the untouched F18 artifacts under the same scenarios
venv/Scripts/python.exe -m f19_browser.run \
  --domains restaurant inventory appointment expense library \
  --results-dir f20_audit/legacy_results --artifacts-dir f20_audit/legacy_artifacts

# tests
venv/Scripts/python.exe -m unittest test_f20_shell
venv/Scripts/python.exe -m unittest f18_audit.tests.test_field_runtime
venv/Scripts/python.exe -m unittest discover -s remediation/tests -t .
venv/Scripts/python.exe -m unittest test_domain test_smoke test_scaffold test_reliability test_router
```

Artifacts: `f20_audit/browser_results/` (per-case JSON), `f20_audit/logs/`
(generation and browser logs), `f20_audit/deterministic/`, `f20_audit/llm_*_shell/`
(generated projects), `f20_audit/f19_baseline/` (the F19 results as they stood
before F20).
