"""Generate the two fresh real-LLM applications for F20, in their own folders.

This runs the production orchestration path unchanged (real planner, real
architecture, real scaffold) — the only addition is the observation wrapper that
records the plan and the architecture for the report. Nothing is stubbed.

The two F18 applications are left untouched; these are new projects under
``f20_audit/llm_<scenario>_shell``.

Usage:
    python f20_audit/run_llm_shell.py [project learning]
"""

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "f20_audit"
LOGS = BASE / "logs"
RUNS = (("project", "llm_project_shell"), ("learning", "llm_learning_shell"))


def run(scenario_id, directory):
    workdir = BASE / directory
    workdir.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"{directory}.log"
    started = time.time()
    with log.open("w", encoding="utf-8") as handle:
        process = subprocess.run(
            [sys.executable, str(ROOT / "audit" / "run_llm.py"), scenario_id],
            cwd=workdir,
            stdout=handle,
            stderr=subprocess.STDOUT,
        )
    trace_file = workdir / "llm_trace.json"
    trace = json.loads(trace_file.read_text(encoding="utf-8")) if trace_file.exists() else {}
    outputs = sorted((workdir / "output").glob("*")) if (workdir / "output").is_dir() else []
    return {
        "scenario": scenario_id,
        "directory": str(workdir),
        "exit_code": process.returncode,
        "pipeline_success": trace.get("pipeline_success"),
        "output": str(outputs[0]) if outputs else "",
        "seconds": round(time.time() - started, 1),
        "log": str(log),
    }


def main(argv):
    wanted = argv[1:] or [scenario for scenario, _ in RUNS]
    records = []
    for scenario_id, directory in RUNS:
        if scenario_id not in wanted:
            continue
        print(f"=== fresh real-LLM run: {scenario_id}", flush=True)
        record = run(scenario_id, directory)
        print(
            f"{scenario_id}: exit={record['exit_code']} success={record['pipeline_success']} "
            f"{record['seconds']}s -> {record['output']}",
            flush=True,
        )
        records.append(record)
    (BASE / "llm_runs.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    return 0 if all(record["pipeline_success"] for record in records) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
