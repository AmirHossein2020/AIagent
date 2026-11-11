"""Aggregate every audit log into test_results.json and audit_summary.json."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from audit.verify_domain import check  # noqa: E402

AUDIT = ROOT / "audit"
LOGS = AUDIT / "logs"
SCENARIOS = ["appointment", "expense", "library", "project", "learning", "restaurant"]


def load(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def last(pattern, text, default=""):
    matches = re.findall(pattern, text, re.M)
    return matches[-1] if matches else default


def suite(name, log_name, classification):
    path = LOGS / log_name
    text = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
    ran = last(r"^Ran (\d+) tests", text, "0")
    failures = re.findall(r"^(?:FAIL|ERROR): (\S+)", text, re.M)
    failed_count = last(r"FAILED \(failures=(\d+)(?:, errors=(\d+))?\)", text, None)
    ok = bool(re.search(r"^OK$", text, re.M))
    return {
        "suite": name,
        "classification": classification,
        "log": str(path.relative_to(ROOT)),
        "tests_run": int(ran),
        "result": "PASS" if ok else "FAIL",
        "findings": failures,
        "raw_result_line": last(r"^(?:OK|FAILED.*)$", text, "not run"),
    }


def recompute(records, output_key="output"):
    for record in records:
        output = record.get(output_key) or ""
        if output and Path(output).exists():
            checks = check(record["scenario"], output)
            record["domain_checks"] = checks
            record["domain_passed"] = sum(1 for item in checks if item["status"] == "PASS")
            record["domain_total"] = len(checks)
    return records


def parse_tests(log_name):
    """Pair every unittest test id in a verbose log with its outcome."""
    path = LOGS / log_name
    if not path.exists():
        return []
    rows = []
    pending = None
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        match = re.match(r"^(test_\w+) \(([\w.]+)\)", line)
        if match:
            pending = {"test": match.group(1), "class": match.group(2).rsplit(".", 2)[-2]}
            status = re.search(r"\.\.\. (ok|FAIL|ERROR)", line)
            if status:
                pending["status"] = status.group(1)
                rows.append(pending)
                pending = None
            continue
        if pending:
            status = re.search(r"\.\.\. (ok|FAIL|ERROR)|^(ok|FAIL|ERROR)$", line)
            if status:
                pending["status"] = status.group(1) or status.group(2)
                rows.append(pending)
                pending = None
    return rows


def runtime_checks(log_path):
    path = Path(log_path)
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="ignore")
    return last(r"Integration result: PASSED \((\d+) checks\)", text, "")


def main():
    deterministic = recompute(load(AUDIT / "scenario_runs.json", []))
    llm = recompute(load(AUDIT / "llm_runs.json", []))
    for record in deterministic + llm:
        record["runtime_checks"] = runtime_checks(record.get("log", ""))

    business = {}
    for scenario in SCENARIOS:
        payload = load(LOGS / f"business_{scenario}.json", {})
        business[scenario] = payload.get("rules", [])
    backends = {scenario: load(LOGS / f"backend_{scenario}.json", {}) for scenario in SCENARIOS}

    frontends = {}
    for scenario in SCENARIOS:
        payload = load(LOGS / f"frontend_{scenario}.json", {})
        checks = payload.get("checks", [])
        frontends[scenario] = {
            "checks": checks,
            "passed": sum(1 for item in checks if item["status"] == "PASS"),
            "failed": sum(1 for item in checks if item["status"] == "FAIL"),
            "failures": [item["name"] for item in checks if item["status"] == "FAIL"],
        }

    suites = [
        suite("existing repository suite", "baseline_suite.log", "existing unit/static/runtime"),
        suite(
            "adversarial contract tests",
            "adversarial_contract.log",
            "unit (in-process)",
        ),
        suite(
            "conformance mismatch tests",
            "conformance_mismatch.log",
            "unit (in-process, temp workspaces)",
        ),
        suite(
            "reliability tests",
            "reliability_tests.log",
            "mocked providers (no network)",
        ),
    ]

    business_rules = [rule for rules in business.values() for rule in rules]
    business_counts = {
        status: sum(1 for rule in business_rules if rule["status"] == status)
        for status in ("PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE")
    }

    test_results = {
        "repository_state": {
            "commit": "2accd815d6ae906713e469bc755586aef8848d8d",
            "branch": "main",
            "worktree": "dirty: 13 modified tracked files from the domain upgrade, plus untracked core/domain.py, agents/domain_generator.py, agents/domain_validator.py, acceptance/, acceptance2/, audit/",
            "production_code_modified_by_audit": False,
        },
        "suites": suites,
        "deterministic_scenarios": deterministic,
        "real_llm_runs": llm,
        "business_rules": business,
        "business_rule_counts": business_counts,
        "backend_checks": backends,
        "frontend_checks": {
            "method": "audit/verify_frontend.py (npm install, npm run build, file set, import/export resolution, api.js vs Django routes, form field coverage, component roles, Todo scan)",
            "log": "audit/logs/frontend_all.log",
            "scenarios": frontends,
            "totals": {
                "passed": sum(item["passed"] for item in frontends.values()),
                "failed": sum(item["failed"] for item in frontends.values()),
            },
        },
        "browser_runtime_check": {
            "classification": "runtime (Chromium)",
            "record": "audit/logs/ui_runtime_check.md",
            "result": "FAIL: TypeError in the row component; every resource page renders blank",
            "scenario": "appointment",
        },
        "audit_tests": {
            "adversarial_contract": parse_tests("adversarial_contract.log"),
            "conformance_mismatch": parse_tests("conformance_mismatch.log"),
            "reliability": parse_tests("reliability_tests.log"),
        },
        "reproductions": [
            {
                "defect": "F1 List/Item role swap",
                "script": "audit/repro_frontend_naming.py",
                "log": "audit/logs/repro_frontend_naming.log",
                "exit_code": 0,
            },
            {
                "defect": "F7 architecture component collision",
                "script": "audit/repro_architecture_component_binding.py",
                "log": "audit/logs/repro_architecture_binding.log",
                "exit_code": 1,
            },
        ],
    }
    (AUDIT / "test_results.json").write_text(json.dumps(test_results, indent=2), encoding="utf-8")

    total_suite_tests = sum(item["tests_run"] for item in suites)
    suite_passes = sum(item["tests_run"] - len(item["findings"]) for item in suites)
    summary = {
        "commit": test_results["repository_state"]["commit"],
        "existing_suite": next(item for item in suites if item["suite"].startswith("existing")),
        "audit_suites": {
            "tests": total_suite_tests - next(item for item in suites if item["suite"].startswith("existing"))["tests_run"],
            "passed": suite_passes - (next(item for item in suites if item["suite"].startswith("existing"))["tests_run"] - len(next(item for item in suites if item["suite"].startswith("existing"))["findings"])),
            "findings": [
                finding for item in suites if not item["suite"].startswith("existing") for finding in item["findings"]
            ],
        },
        "deterministic_scenarios": [
            {
                "scenario": record["scenario"],
                "exit_code": record["exit_code"],
                "runtime_checks": record.get("runtime_checks"),
                "domain": f"{record['domain_passed']}/{record['domain_total']}",
                "seconds": record["seconds"],
            }
            for record in deterministic
        ],
        "real_llm_runs": [
            {
                "scenario": record["scenario"],
                "prompt": record["prompt_flavour"],
                "success": record.get("pipeline_success"),
                "exit_code": record["exit_code"],
                "domain": f"{record['domain_passed']}/{record['domain_total']}",
                "seconds": record["seconds"],
            }
            for record in llm
        ],
        "business_rules": business_counts,
        "backend_projects_passing": sum(
            1 for item in backends.values() if item.get("summary", {}).get("passed")
        ),
        "frontend_checks": {
            "passed": sum(item["passed"] for item in frontends.values()),
            "failed": sum(item["failed"] for item in frontends.values()),
            "failures": {
                scenario: item["failures"] for scenario, item in frontends.items() if item["failures"]
            },
        },
    }
    (AUDIT / "audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
