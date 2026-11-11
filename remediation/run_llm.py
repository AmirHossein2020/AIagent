"""Fresh real-provider run through the production orchestration path.

Only observation wrappers are added (to record the plan and architecture); no
behaviour is stubbed or patched.

Usage (from a dedicated empty working directory):
    python remediation/run_llm.py <key>
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from remediation.prompts import PROMPTS  # noqa: E402
from core.orchestrator import Orchestrator  # noqa: E402


def main(argv):
    key = argv[1]
    request = PROMPTS[key]
    orchestrator = Orchestrator()
    trace = {"scenario": key, "request": request, "started": time.time()}

    original_plan = orchestrator.manager.plan_project
    original_design = orchestrator.architecture.design

    def plan_with_trace(description):
        result = original_plan(description)
        trace["planner_output"] = result
        return result

    def design_with_trace(plan):
        result = original_design(plan)
        trace["architecture"] = result
        return result

    orchestrator.manager.plan_project = plan_with_trace
    orchestrator.architecture.design = design_with_trace
    success = orchestrator.build_project(request)
    trace["pipeline_success"] = success
    trace["seconds"] = round(time.time() - trace["started"], 1)
    Path("llm_trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print(f"REMEDIATION LLM RESULT: {key}={success}")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
