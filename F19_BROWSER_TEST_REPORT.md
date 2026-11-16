# F19 — Automated Browser Verification Report

## Which question this answers

Every claim in this report comes from a real Chromium window driving a real
generated React frontend against its real Django API. A build that compiles, a
passing API test or a passing smoke test is **not** counted as browser
verification here; those are recorded elsewhere and are deliberately excluded
from these counts.

The framework lives in `f19_browser/` and is re-runnable after any future
generation: it discovers generated projects, stages them on a work disk, starts
both services, drives the UI, records cases, and removes everything it created.

## Verdict

**CONDITIONALLY READY** — the framework runs every required scenario on all five deterministic domains and on real-LLM applications, but real-LLM applications fail browser cases listed below

* 7 projects driven in Chromium: 5 deterministic, 2 real-LLM.
* 463 cases passed, 2 failed, 18 skipped, 0 errors.
* A skip always names the attribute of the contract that made the case inapplicable; a skip is never reported as a success.
* Report generated 2026-11-15 14:22:26 from `f19_browser/results/`.

## Results at a glance

| Domain | Kind | Verdict | PASS | FAIL | SKIP | ERROR | Seconds | Result file |
|---|---|---|---|---|---|---|---|---|
| appointment | deterministic | PASS (with skips) | 74 | 0 | 2 | 0 | 31 | [appointment.json](f19_browser/results/appointment.json) |
| expense | deterministic | PASS (with skips) | 56 | 0 | 4 | 0 | 26 | [expense.json](f19_browser/results/expense.json) |
| inventory | deterministic | PASS (with skips) | 61 | 0 | 1 | 0 | 28 | [inventory.json](f19_browser/results/inventory.json) |
| library | deterministic | PASS (with skips) | 74 | 0 | 1 | 0 | 26 | [library.json](f19_browser/results/library.json) |
| llm:learning | real-LLM | FAIL | 57 | 1 | 4 | 0 | 25 | [llm-learning.json](f19_browser/results/llm-learning.json) |
| llm:project | real-LLM | FAIL | 67 | 1 | 4 | 0 | 31 | [llm-project.json](f19_browser/results/llm-project.json) |
| restaurant | deterministic | PASS (with skips) | 74 | 0 | 2 | 0 | 34 | [restaurant.json](f19_browser/results/restaurant.json) |
| **total** | 7 projects |  | **463** | **2** | **18** | **0** |  |  |

## Scenario coverage

| Brief | Scenario group | What it drives |
|---|---|---|
| A | A. navigation | heading, document title, shared shell root, one control per resource, every page opens and its list/form render |
| B | B. field controls, B. field controls / typed values | the control each field type renders in the create form and in the inline editor, then the value the list shows after a round trip |
| C | C. CRUD | create, second create, edit, duplicate check, reload persistence, single delete, DOM/API agreement |
| D | D. relationships | select a real foreign key, label instead of raw id, change it in the editor, clear an optional relation, check and uncheck a many-to-many |
| E | E. date and time, E. date and time / timezone | datetime-local entry, displayed local value, stored instant, then the same flow in an `Asia/Tehran` browser |
| F | F. reliability, F. reliability / empty collection | empty required field, rapid double submit, slow list response, aborted API, recovery after the API returns, 55-record pagination |
| G | G. responsive behaviour | 1280x900 and 390x844: no horizontal overflow, usable form, reachable navigation |

## Findings

2 browser case(s) failed. Each one is a rendered-DOM fact, not an inference from a build or an API call.

### llm:learning: the shell uses the shared main.app root element

* **Status**: FAIL
* **Group**: A. navigation
* **Page**: /
* **Control**: —
* **Browser action**: inspect the document root
* **Expected**: a <main class="app"> shell root, as the frontend template renders
* **Actual**: div.app
* **Reproduce**: `venv/Scripts/python.exe -m f19_browser.run --domains <label> --groups navigation` with `<label>` set to the domain above
* **Screenshot**: [A._navigation-the_shell_uses_the_shared_main.app_root_element.png](f19_browser/artifacts/llm-learning/A._navigation-the_shell_uses_the_shared_main.app_root_element.png)

![the shell uses the shared main.app root element](f19_browser/artifacts/llm-learning/A._navigation-the_shell_uses_the_shared_main.app_root_element.png)

**Why it fails.** The real-LLM frontend renders `<div class="app">` with an inner `<main>` and puts its navigation in a plain `<nav class="nav">`. The class-based styling still applies, but the navigation is not `nav.tabs`, so the `.tab` rules never match: the screenshot shows unstyled browser buttons where the deterministic applications show pill-shaped tabs. The static F18 validator accepts this app because `check_app_shell` only requires `./App.css`, an `<h1>` and a `role="alert"`.

**What it does not mean.** The generated files exist, the frontend builds and the API answers; the defect is in what the browser renders, which is exactly what a build check cannot see.

### llm:project: the shell offers one navigation control per resource

* **Status**: FAIL
* **Group**: A. navigation
* **Page**: /
* **Control**: —
* **Browser action**: count the navigation controls
* **Expected**: 4 navigation controls, one per resource
* **Actual**: no navigation controls: every page is rendered at once
* **Reproduce**: `venv/Scripts/python.exe -m f19_browser.run --domains <label> --groups navigation` with `<label>` set to the domain above
* **Screenshot**: [A._navigation-the_shell_offers_one_navigation_control_per_resource.png](f19_browser/artifacts/llm-project/A._navigation-the_shell_offers_one_navigation_control_per_resource.png)

![the shell offers one navigation control per resource](f19_browser/artifacts/llm-project/A._navigation-the_shell_offers_one_navigation_control_per_resource.png)

**Why it fails.** The real-LLM App.jsx renders all four resource pages one after another inside `main.app` and keeps `active` in state without ever using it, so there is no tab row and no page transition. The application works, but on a 390x844 viewport every form and list is stacked in one column, and there is nothing for the navigation cases to click.

**What it does not mean.** The generated files exist, the frontend builds and the API answers; the defect is in what the browser renders, which is exactly what a build check cannot see.

## How to run it

Prerequisites: Playwright for Python (`pip install playwright`), a
Chromium-based browser already installed on the machine (Edge or Chrome — no
`playwright install` browser download is used), and `npm` on `PATH` for the
frontend dependencies. Nothing else is added to the pipeline's runtime
requirements: the framework is only imported by its own entry points.

```bash
# one domain
venv/Scripts/python.exe -m f19_browser.run --domains library

# every discovered project: the five deterministic domains and both real-LLM apps
venv/Scripts/python.exe -m f19_browser.run --all

# a real-LLM project by label
venv/Scripts/python.exe -m f19_browser.run --domains llm:learning

# regenerate this report from the newest result files
venv/Scripts/python.exe -m f19_browser.report

# useful switches
--groups navigation crud relationships   # only these scenario functions
--headed                                 # watch the browser
--keep                                   # keep the staged copy for inspection
--purge-deps                             # drop the shared dependency store
--work-root D:/f19_work                  # where staging and node_modules live
```

Exit status is `0` only when every domain passes; a failure of any case,
including a FAIL in a real-LLM app, returns `1`.

### What one run does, per domain

1. `f19_browser.contracts` finds the generated project and rebuilds the contract
   it was generated from (`scenario_trace.json` / `llm_trace.json`, falling back
   to the generated `fieldSchema.js`).
2. `f19_browser.staging` copies the project to the work disk and links a
   `node_modules` from a store keyed by the exact `package.json` +
   `package-lock.json` content. The source project is never written to.
3. `f19_browser.servers` migrates an isolated SQLite database and starts the
   Django API and the Vite frontend on free ports, reusing
   `core.smoke.SmokeTester` (readiness is an HTTP 200 on `/` and a non-5xx
   collection route, not a startup banner).
4. `f19_browser.browser` opens Chromium (system Edge/Chrome, no bundled
   download), attaches console/network/page-error listeners, and exposes UI-level
   helpers (tabs, controls, forms, editors, alerts).
5. `f19_browser.scenarios` runs the groups A–G plus a second browser context in
   `Asia/Tehran` for the timezone cases.
6. The context managers stop the server process trees by PID and unlink the
   staged copy and its dependency link; the artifacts, results and log stay.

## What this report does not claim

* **Not every field type appears in every domain.** `float` never appears in any
  of the seven contracts (only `decimal`, which renders through the same
  control), so the `float` control shape is asserted only by the shared
  `_expected_shape` table, never observed in a browser. Adding a `float` field to
  a deterministic fixture would close this.
* **An optional foreign key is cleared in one domain only** (`inventory` /
  `stock_movement.supplier`). The other six contracts have no optional relation,
  so the case is recorded as SKIP there, with the reason.
* **A many-to-many relation is exercised in one domain only** (`library` /
  `book.authors`).
* **Dates and datetimes**: `expense` has no datetime field, so its two datetime
  cases are SKIP; three deterministic domains and neither real-LLM app carry a
  datetime.
* **Concurrency is single-user.** Two browser tabs editing the same record is
  out of scope; a lost-update test would need a second context and a stated
  merge policy.
* **No accessibility audit.** Roles and labels are used as selectors, but
  contrast, focus order and screen-reader behaviour are not asserted.
* **The deterministic suite writes to a throwaway database.** Each run migrates
  a fresh SQLite file inside the staged copy; generated artifacts on the source
  disk are untouched.

## Proposed integration with the pipeline (not applied)

Nothing in `agents/validator.py`, `core/orchestrator.py` or the READY criteria
was changed by F19. This is the contract for review.

### Shape

```python
# f19_browser/gate.py (proposed, not written)
def verify_project(project_dir, contract, groups=GATE_GROUPS) -> BrowserVerdict
```

* `BrowserVerdict` carries `passed: bool`, `reason: str`, `cases: list` and
  `artifacts_dir`. It is produced by the same `run_domain` machinery this report
  uses, so a pipeline run and a manual run cannot disagree.
* It is a **post-validation stage**: it runs after `ProjectValidatorAgent`
  accepts the project statically, never instead of it, and after the frontend
  dependencies can be installed.

### Why the static validator does not already cover this

`ProjectValidatorAgent.check_app_shell` reads `App.jsx` for `./App.css`, an
`<h1>` and a `role="alert"`, but it does not require the shared shell root or
the tab row. Both real-LLM applications passed the F18 static validation and
still fail a browser case here (`div.app` instead of `main.app`; no navigation
control at all). The browser gate is what turns those into visible results.

### Proposed READY criteria

| Tier | Groups | Effect on READY |
|---|---|---|
| Gate | A. navigation, C. CRUD, F. reliability | every case must PASS; a SKIP is allowed only when the contract lacks the feature, and is reported |
| Advisory | B. field controls, D. relationships, E. date and time, G. responsive | reported in the run summary; does not block READY until two consecutive clean cycles |
| Infrastructure | setup, servers, browser launch | an ERROR is NOT READY, never a SKIP |

* A `FAIL` in the gate tier blocks READY and names the failed case, page and
  control in the pipeline report.
* `SKIP` never counts as success. The advisory tier exists so that a new
  scenario cannot silently demote a project that the previous criteria accepted;
  it should be promoted to the gate tier once it has run clean twice.
* Timezone handling is a gate case only for projects whose contract contains a
  datetime field.

### Cost

Roughly 30 s per domain once the dependency store exists, plus one
`npm install` per distinct frontend manifest (about 7 s here), and about 120 MB
of disk per dependency store key on the work disk. The deterministic suite plus
both real-LLM apps completes in about 3.5 minutes on one machine.

## Artifacts kept from this run

* Result files: `f19_browser/results/` (one JSON per domain, every case with its evidence)
* Failure screenshots and per-case images: `f19_browser/artifacts/` (2 images)
* Run log: `f19_browser/logs/` (one file per invocation, plus `full-run.txt` for the suite run)

Each failed case stores the DOM text it read, the console errors and the failed network requests seen since the previous completed case, and a full-page screenshot path, so a failure can be re-checked without re-running the suite.
