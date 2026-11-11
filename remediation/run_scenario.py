"""Deterministic end-to-end run of one scenario, with no workarounds installed.

The planner, architect and optional App.jsx rewrite are stubbed with the fixture
plan (audit/scenarios.py); everything else is the production path: contract
validation, architecture binding, deterministic scaffolding, static validation,
npm build and the runtime integration suite.

Usage (from remediation/generated_outputs/<scenario>):
    python ../../run_scenario.py <scenario-id>
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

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
    request = scenario.get("paraphrase") if "--paraphrase" in argv else scenario["request"]
    plan = validate_plan(
        {
            "project_name": f"Remediation {scenario['title']}",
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
    success = orchestrator.build_project(request)
    trace["pipeline_success"] = success
    Path("scenario_trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print(f"REMEDIATION SCENARIO RESULT: {scenario_id}={success}")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
