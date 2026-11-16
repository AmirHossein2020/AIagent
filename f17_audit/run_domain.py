"""Generate one domain deterministically for the F17 audit.

Same production path as `remediation/run_scenario.py`: only the planner and the
architect are replaced by the domain fixture (the audit's own scenario data or
an F17 plan file), and the LLM App.jsx rewrite is disabled. Everything else --
contract validation, scaffolding, validation, npm build and runtime smoke --
is the production code path.

Usage (from f17_audit/outputs/<domain>):
    python ../../../run_domain.py <domain>
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from audit.scenarios import SCENARIOS  # noqa: E402
from core.domain import bind_architecture, contract_from_plan  # noqa: E402
from core.orchestrator import Orchestrator  # noqa: E402
from core.project_contract import validate_plan  # noqa: E402

PLAN_DIR = Path(__file__).resolve().parent / "plans"


def fixture(domain):
    if domain in SCENARIOS:
        scenario = SCENARIOS[domain]
        return {
            "title": scenario["title"],
            "request": scenario["request"],
            "resources": scenario["plan"],
        }
    path = PLAN_DIR / f"{domain}.json"
    if not path.exists():
        raise SystemExit(f"unknown domain {domain!r}: no scenario and no {path}")
    return json.loads(path.read_text(encoding="utf-8"))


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
        print("domain required")
        return 2
    domain = argv[1]
    fixture_data = fixture(domain)
    plan = validate_plan(
        {
            "project_name": f"F17 {fixture_data['title']}",
            "resources": fixture_data["resources"],
            "backend_tasks": ["Implement the REST API"],
            "frontend_tasks": ["Implement the interface"],
        },
        fixture_data["request"],
    )
    contract = contract_from_plan(plan)
    bind_architecture(contract, architecture_for(plan))

    orchestrator = Orchestrator()
    orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
    orchestrator.architecture = SimpleNamespace(design=lambda _: architecture_for(plan))
    orchestrator.frontend_generator = SimpleNamespace(generate=lambda *args, **kwargs: {})
    trace = {
        "domain": domain,
        "request": fixture_data["request"],
        "planner_output": plan,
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
    success = orchestrator.build_project(fixture_data["request"])
    trace["pipeline_success"] = success
    Path("scenario_trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print(f"F17 DETERMINISTIC RESULT: {domain}={success}")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
