"""Run the six deterministic scenarios (no shims) and verify each domain."""

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from audit.scenarios import SCENARIOS  # noqa: E402
from audit.verify_domain import check  # noqa: E402

BASE = ROOT / "remediation" / "generated_outputs"
LOGS = ROOT / "remediation" / "logs"


def run(scenario_id):
    workdir = BASE / scenario_id
    workdir.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"scenario_{scenario_id}.log"
    started = time.time()
    with log.open("w", encoding="utf-8") as handle:
        process = subprocess.run(
            [sys.executable, str(ROOT / "remediation" / "run_scenario.py"), scenario_id],
            cwd=workdir,
            stdout=handle,
            stderr=subprocess.STDOUT,
            text=True,
        )
    outputs = sorted((workdir / "output").glob("*")) if (workdir / "output").is_dir() else []
    checks = check(scenario_id, outputs[0]) if outputs else []
    return {
        "scenario": scenario_id,
        "title": SCENARIOS[scenario_id]["title"],
        "request": SCENARIOS[scenario_id]["request"],
        "exit_code": process.returncode,
        "seconds": round(time.time() - started, 1),
        "output": str(outputs[0]) if outputs else "",
        "domain_checks": checks,
        "domain_passed": sum(1 for item in checks if item["status"] == "PASS"),
        "domain_total": len(checks),
        "log": str(log),
    }


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    selected = [arg for arg in sys.argv[1:] if not arg.startswith("-")] or list(SCENARIOS)
    records = []
    for scenario_id in selected:
        print(f"=== {scenario_id}", flush=True)
        record = run(scenario_id)
        print(
            f"{scenario_id}: exit={record['exit_code']} domain={record['domain_passed']}/"
            f"{record['domain_total']} {record['seconds']}s",
            flush=True,
        )
        records.append(record)
        (ROOT / "remediation" / "scenario_runs.json").write_text(
            json.dumps(records, indent=2), encoding="utf-8"
        )
    return 0 if all(record["exit_code"] == 0 for record in records) else 1


if __name__ == "__main__":
    sys.exit(main())
