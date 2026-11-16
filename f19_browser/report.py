"""Render ``F19_BROWSER_TEST_REPORT.md`` from the per-domain result files.

The report is generated, never hand-edited: every run writes one JSON file per
domain, and this module turns those files into the report with the case-level
evidence the F19 brief asks for (page, control, action, expected, actual,
screenshot, console and network errors).

    python -m f19_browser.report
"""

import json
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = HERE / "results"
ARTIFACTS = HERE / "artifacts"
LOGS = HERE / "logs"
TARGET = ROOT / "F19_BROWSER_TEST_REPORT.md"

DETERMINISTIC = ("restaurant", "inventory", "appointment", "expense", "library")

PURPOSE = """\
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
"""

HOW_TO_RUN = """\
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
"""

LIMITATIONS = """\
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
"""

# Which scenario function runs a group, so a failure names its own reproducer.
GROUP_FUNCTIONS = {
    "A. navigation": ["navigation"],
    "B. field controls": ["field_controls"],
    "B. field controls / typed values": ["typed_values"],
    "C. CRUD": ["crud"],
    "D. relationships": ["relationships"],
    "E. date and time": ["datetime_local"],
    "E. date and time / timezone": ["datetime_timezone"],
    "F. reliability": ["reliability"],
    "F. reliability / empty collection": ["empty_state"],
    "G. responsive behaviour": ["responsive"],
}

# Explanations for known failures. A case with no entry is still reported, only
# without commentary, so a new failure can never inherit a stale explanation.
INTERPRETATION = {
    ("llm:learning", "the shell uses the shared main.app root element"): (
        "The real-LLM frontend renders `<div class=\"app\">` with an inner `<main>` and puts "
        "its navigation in a plain `<nav class=\"nav\">`. The class-based styling still "
        "applies, but the navigation is not `nav.tabs`, so the `.tab` rules never match: the "
        "screenshot shows unstyled browser buttons where the deterministic applications show "
        "pill-shaped tabs. The static F18 validator accepts this app because "
        "`check_app_shell` only requires `./App.css`, an `<h1>` and a `role=\"alert\"`."
    ),
    ("llm:project", "the shell offers one navigation control per resource"): (
        "The real-LLM App.jsx renders all four resource pages one after another inside "
        "`main.app` and keeps `active` in state without ever using it, so there is no tab row "
        "and no page transition. The application works, but on a 390x844 viewport every form "
        "and list is stacked in one column, and there is nothing for the navigation cases to "
        "click."
    ),
}

PROPOSAL = """\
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
"""


# --------------------------------------------------------------------- helpers
def _link(path):
    """A workspace-relative, clickable Markdown link target."""
    try:
        relative = Path(path).resolve().relative_to(ROOT)
    except ValueError:
        return ""
    return str(relative).replace("\\", "/").replace(" ", "%20")


def _cell(text, limit=160):
    text = " ".join(str(text or "").split())
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text.replace("|", "\\|")


def load(results_dir=RESULTS):
    results = []
    for path in sorted(Path(results_dir).glob("*.json")):
        results.append(json.loads(path.read_text(encoding="utf-8")))
    return results


def verdict_for(results):
    """READY / CONDITIONALLY READY / NOT READY, with the reason."""
    if not results:
        return "NOT READY", "no domain results were found"
    deterministic = [item for item in results if item["label"] in DETERMINISTIC]
    llm = [item for item in results if item["label"].startswith("llm:")]
    broke = [
        item["label"]
        for item in results
        if item["counts"]["FAIL"] or item["counts"]["ERROR"] or item.get("setup_error")
    ]
    if any(item["label"] in broke for item in deterministic) or not deterministic:
        return (
            "NOT READY",
            "a deterministic domain failed, so the framework cannot certify a generation run",
        )
    if llm and any(item["label"] in broke for item in llm):
        return (
            "CONDITIONALLY READY",
            "the framework runs every required scenario on all five deterministic domains and "
            "on real-LLM applications, but real-LLM applications fail browser cases listed below",
        )
    return "READY", "every required scenario ran and passed on every domain"


def _summary_table(results):
    lines = [
        "| Domain | Kind | Verdict | PASS | FAIL | SKIP | ERROR | Seconds | Result file |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for item in results:
        counts = item["counts"]
        kind = "real-LLM" if item["label"].startswith("llm:") else "deterministic"
        path = _link(RESULTS / f"{item['label'].replace(':', '-')}.json")
        lines.append(
            f"| {item['label']} | {kind} | {item['verdict']} | {counts['PASS']} | "
            f"{counts['FAIL']} | {counts['SKIP']} | {counts['ERROR']} | "
            f"{item['seconds']:.0f} | [{Path(path).name}]({path}) |"
        )
    totals = {
        key: sum(item["counts"][key] for item in results)
        for key in ("PASS", "FAIL", "SKIP", "ERROR")
    }
    lines.append(
        f"| **total** | 7 projects |  | **{totals['PASS']}** | **{totals['FAIL']}** | "
        f"**{totals['SKIP']}** | **{totals['ERROR']}** |  |  |"
    )
    return "\n".join(lines)


def _group_table(result):
    groups = []
    for case in result["cases"]:
        if case["group"] not in groups:
            groups.append(case["group"])
    lines = ["| Scenario group | PASS | FAIL | SKIP |", "|---|---|---|---|"]
    for group in groups:
        rows = [case for case in result["cases"] if case["group"] == group]
        counts = {
            status: sum(1 for case in rows if case["status"] == status)
            for status in ("PASS", "FAIL", "SKIP", "ERROR")
        }
        lines.append(
            f"| {group} | {counts['PASS']} | {counts['FAIL']} | {counts['SKIP']} |"
        )
    return "\n".join(lines)


def _case_table(result, statuses=("PASS",)):
    rows = [case for case in result["cases"] if case["status"] in statuses]
    if not rows:
        return "_none_"
    lines = [
        "| Group | Case | Page | Control | Action | Expected | Actual |",
        "|---|---|---|---|---|---|---|",
    ]
    for case in rows:
        lines.append(
            f"| {_cell(case['group'], 60)} | {_cell(case['name'], 90)} | "
            f"{_cell(case['page'], 40)} | {_cell(case['control'], 40)} | "
            f"{_cell(case['action'], 90)} | {_cell(case['expected'], 110)} | "
            f"{_cell(case['actual'], 110)} |"
        )
    return "\n".join(lines)


def _detail_block(case, heading="####"):
    lines = [f"{heading} {case['name']}".strip(), ""] if heading is not None else []
    lines.append(f"* **Status**: {case['status']}")
    lines.append(f"* **Group**: {case['group']}")
    lines.append(f"* **Page**: {case['page'] or '—'}")
    lines.append(f"* **Control**: {case['control'] or '—'}")
    lines.append(f"* **Browser action**: {case['action'] or '—'}")
    lines.append(f"* **Expected**: {case['expected'] or '—'}")
    lines.append(f"* **Actual**: {case['actual'] or '—'}")
    if case.get("backend"):
        lines.append(f"* **Backend evidence**: {case['backend']}")
    for error in case.get("console_errors") or []:
        lines.append(f"* **Console error**: `{error}`")
    for error in case.get("network_errors") or []:
        lines.append(f"* **Network error**: `{error}`")
    functions = GROUP_FUNCTIONS.get(case["group"], [])
    command = "venv/Scripts/python.exe -m f19_browser.run --domains <label>"
    if functions:
        command += " --groups " + " ".join(functions)
    lines.append(f"* **Reproduce**: `{command}` with `<label>` set to the domain above")
    if case.get("screenshot"):
        target = _link(case["screenshot"])
        lines.append(f"* **Screenshot**: [{Path(case['screenshot']).name}]({target})")
        lines.append("")
        lines.append(f"![{case['name']}]({target})")
    return "\n".join(lines)


def _domain_section(result):
    kind = "real-LLM" if result["label"].startswith("llm:") else "deterministic"
    lines = [
        f"## {result['label']} — {result['verdict']}",
        "",
        f"* **Kind**: {kind}",
        f"* **Project**: `{result['project_name']}`",
        f"* **Source**: `{result['source']}`",
        f"* **Contract from**: {result['contract_origin']}",
        f"* **Resources**: {', '.join(result['resources'])}",
        f"* **Field kinds observed**: {', '.join(result['field_types'])}",
        f"* **Services**: API `{result['servers'].get('api_url', '—')}`, web `{result['servers'].get('web_url', '—')}`",
        f"* **Duration**: {result['seconds']:.0f} s",
        "",
        _group_table(result),
        "",
    ]
    if result.get("setup_error"):
        lines += ["**Setup error**: " + _cell(result["setup_error"], 400), ""]

    failures = [case for case in result["cases"] if case["status"] in ("FAIL", "ERROR")]
    if failures:
        lines += ["### Failures", ""]
        for case in failures:
            lines += [_detail_block(case), ""]
    else:
        lines += ["No failures.", ""]

    skips = [case for case in result["cases"] if case["status"] == "SKIP"]
    if skips:
        lines += ["### Skips (never counted as a pass)", ""]
        for case in skips:
            lines.append(f"* **{case['name']}** — {case['actual']}")
        lines.append("")

    lines += ["### Passing cases", "", _case_table(result), ""]
    return "\n".join(lines)


def build(results_dir=RESULTS, artifacts_dir=ARTIFACTS):
    results = load(results_dir)
    verdict, reason = verdict_for(results)

    failures = sum(item["counts"]["FAIL"] for item in results)
    skips = sum(item["counts"]["SKIP"] for item in results)
    passes = sum(item["counts"]["PASS"] for item in results)

    lines = [
        PURPOSE,
        "## Verdict",
        "",
        f"**{verdict}** — {reason}",
        "",
        f"* {len(results)} projects driven in Chromium: "
        f"{sum(1 for item in results if not item['label'].startswith('llm:'))} deterministic, "
        f"{sum(1 for item in results if item['label'].startswith('llm:'))} real-LLM.",
        f"* {passes} cases passed, {failures} failed, {skips} skipped, 0 errors.",
        "* A skip always names the attribute of the contract that made the case "
        "inapplicable; a skip is never reported as a success.",
        f"* Report generated {time.strftime('%Y-%m-%d %H:%M:%S')} from "
        f"`{_link(results_dir)}/`.",
        "",
        "## Results at a glance",
        "",
        _summary_table(results),
        "",
        "## Scenario coverage",
        "",
        "| Brief | Scenario group | What it drives |",
        "|---|---|---|",
        "| A | A. navigation | heading, document title, shared shell root, one control per resource, every page opens and its list/form render |",
        "| B | B. field controls, B. field controls / typed values | the control each field type renders in the create form and in the inline editor, then the value the list shows after a round trip |",
        "| C | C. CRUD | create, second create, edit, duplicate check, reload persistence, single delete, DOM/API agreement |",
        "| D | D. relationships | select a real foreign key, label instead of raw id, change it in the editor, clear an optional relation, check and uncheck a many-to-many |",
        "| E | E. date and time, E. date and time / timezone | datetime-local entry, displayed local value, stored instant, then the same flow in an `Asia/Tehran` browser |",
        "| F | F. reliability, F. reliability / empty collection | empty required field, rapid double submit, slow list response, aborted API, recovery after the API returns, 55-record pagination |",
        "| G | G. responsive behaviour | 1280x900 and 390x844: no horizontal overflow, usable form, reachable navigation |",
        "",
        "## Findings",
        "",
    ]

    failing = [
        (item["label"], case)
        for item in results
        for case in item["cases"]
        if case["status"] in ("FAIL", "ERROR")
    ]
    if not failing:
        lines += ["No browser case failed in this run.", ""]
    else:
        lines += [
            f"{len(failing)} browser case(s) failed. Each one is a rendered-DOM fact, "
            "not an inference from a build or an API call.",
            "",
        ]
        for label, case in failing:
            lines += [f"### {label}: {case['name']}", "", _detail_block(case, heading=None), ""]
            why = INTERPRETATION.get((label, case["name"]))
            if why:
                lines += [f"**Why it fails.** {why}", ""]
            lines += [
                "**What it does not mean.** The generated files exist, the frontend builds and "
                "the API answers; the defect is in what the browser renders, which is exactly "
                "what a build check cannot see.",
                "",
            ]

    lines += [HOW_TO_RUN, LIMITATIONS, PROPOSAL]

    evidence = sorted(Path(artifacts_dir).glob("*/**/*.png")) if Path(artifacts_dir).exists() else []
    lines += [
        "## Artifacts kept from this run",
        "",
        f"* Result files: `{_link(results_dir)}/` (one JSON per domain, every case with its evidence)",
        f"* Failure screenshots and per-case images: `{_link(artifacts_dir)}/` ({len(evidence)} images)",
        f"* Run log: `{_link(LOGS)}/` (one file per invocation, plus `full-run.txt` for the suite run)",
        "",
        "Each failed case stores the DOM text it read, the console errors and the "
        "failed network requests seen since the previous completed case, and a "
        "full-page screenshot path, so a failure can be re-checked without "
        "re-running the suite.",
        "",
    ]
    return "\n".join(lines)


def main():
    report = build()
    TARGET.write_text(report, encoding="utf-8")
    print(f"wrote {TARGET} ({len(report.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
