"""Run one audit scenario through the production orchestrator deterministically.

The LLM planner, architect and the optional App.jsx rewrite are stubbed so the
run is reproducible: the plan fixture from audit/scenarios.py is validated by
the real contract layer, bound by the real bind_architecture(), and then taken
through the real scaffolding, validation, build and runtime smoke test.

Usage (from audit/generated_outputs/<scenario>):
    ../../venv/Scripts/python.exe ../../run_scenario.py <scenario-id>
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from audit import shims  # noqa: E402
from audit.scenarios import SCENARIOS  # noqa: E402
from core.domain import bind_architecture, contract_from_plan  # noqa: E402
from core.orchestrator import Orchestrator  # noqa: E402
from core.project_contract import validate_plan  # noqa: E402


def architecture_for(plan):
    contract = contract_from_plan(plan)
    return {
        "project_name": plan["project_name"],
        "backend_apps": contract.names(),
        "frontend_pages": [resource.page_name for resource in contract.resources],
        "frontend_components": [
            component for resource in contract.resources for component in resource.component_names
        ],
    }


def main(argv):
    if len(argv) < 2:
        print("scenario id required")
        return 2
    scenario_id = argv[1]
    scenario = SCENARIOS[scenario_id]
    if "--no-shim" not in argv:
        # Work around defect A1 (enum value 'completed' treated as a Todo field).
        shims.install(None)
        print("AUDIT SHIM ACTIVE: completed-as-enum-value workaround (see failure_catalog)")
    request = scenario.get("paraphrase") if "--paraphrase" in argv else scenario["request"]
    plan = validate_plan(
        {
            "project_name": f"Audit {scenario['title']}",
            "resources": scenario["plan"],
            "backend_tasks": ["Implement the REST API"],
            "frontend_tasks": ["Implement the interface"],
        },
        request,
    )
    contract = contract_from_plan(plan)
    architecture = bind_architecture(contract, architecture_for(plan))

    orchestrator = Orchestrator()
    orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
    orchestrator.architecture = SimpleNamespace(design=lambda _: architecture_for(plan))
    orchestrator.frontend_generator = SimpleNamespace(generate=lambda *args, **kwargs: {})
    trace = {
        "scenario": scenario_id,
        "request": request,
        "planner_output": plan,
        "architecture": architecture_for(plan),
        "contract": {
            "resources": [
                {
                    "name": resource.name,
                    "model": resource.model,
                    "api_path": resource.api_path,
                    "page": resource.page_name,
                    "components": resource.component_names,
                    "fields": [field.to_dict() for field in resource.fields],
                }
                for resource in contract.resources
            ]
        },
    }
    trace_path = Path("trace.json")
    trace_path.write_text(json.dumps(trace, indent=2), encoding="utf-8")
    success = orchestrator.build_project(request)
    trace["pipeline_success"] = success
    trace_path.write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print(f"AUDIT SCENARIO RESULT: {scenario_id}={success}")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
