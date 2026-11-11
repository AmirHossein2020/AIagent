"""Run the fresh real-provider scenarios and verify their inferred domains."""

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from audit.scenarios import SCENARIOS  # noqa: E402
from audit.verify_domain import check  # noqa: E402

BASE = ROOT / "audit" / "generated_outputs"
LOGS = ROOT / "audit" / "logs"

RUNS = [
    ("expense", True),
    ("library", True),
    ("restaurant", False),
    ("appointment", False),
]


def run(scenario_id, paraphrase):
    workdir = BASE / f"llm_{scenario_id}"
    workdir.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"llm_{scenario_id}.log"
    command = [sys.executable, str(ROOT / "audit" / "run_llm.py"), scenario_id]
    if paraphrase:
        command.append("--paraphrase")
    started = time.time()
    with log.open("w", encoding="utf-8") as handle:
        process = subprocess.run(command, cwd=workdir, stdout=handle, stderr=subprocess.STDOUT)
    outputs = sorted((workdir / "output").glob("*")) if (workdir / "output").is_dir() else []
    trace = {}
    trace_file = workdir / "llm_trace.json"
    if trace_file.exists():
        trace = json.loads(trace_file.read_text(encoding="utf-8"))
    checks = check(scenario_id, outputs[0]) if outputs else []
    return {
        "scenario": scenario_id,
        "title": SCENARIOS[scenario_id]["title"],
        "prompt_flavour": "paraphrase" if paraphrase else "canonical",
        "request": trace.get("request", ""),
        "exit_code": process.returncode,
        "pipeline_success": trace.get("pipeline_success"),
        "seconds": round(time.time() - started, 1),
        "output": str(outputs[0]) if outputs else "",
        "planner_output": trace.get("planner_output"),
        "architecture": trace.get("architecture"),
        "domain_checks": checks,
        "domain_passed": sum(1 for item in checks if item["status"] == "PASS"),
        "domain_total": len(checks),
        "log": str(log),
    }


def main():
    records = []
    for scenario_id, paraphrase in RUNS:
        print(f"=== real LLM: {scenario_id}", flush=True)
        record = run(scenario_id, paraphrase)
        print(
            f"{scenario_id}: exit={record['exit_code']} success={record['pipeline_success']} "
            f"domain={record['domain_passed']}/{record['domain_total']} {record['seconds']}s",
            flush=True,
        )
        records.append(record)
    (ROOT / "audit" / "llm_runs.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
