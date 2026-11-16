"""Generate one F18 domain deterministically (source only, no npm install).

The F17 audit used the full pipeline, which installs node_modules and runs the
runtime smoke test for every domain. The disk cannot hold six installs, so F18
generates the same source through the same generators and validates it against
the contract, then installs and drives one domain at a time in the browser.

Usage (from f18_audit/outputs/<domain>):
    python ../../../f18_audit/run_domain.py <domain>
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agents.domain_generator import DomainTemplateGeneratorAgent  # noqa: E402
from agents.domain_validator import validate_domain_conformance  # noqa: E402
from audit.scenarios import SCENARIOS  # noqa: E402
from core.domain import contract_from_plan  # noqa: E402
from core.project_contract import validate_plan  # noqa: E402
from core.project_workspace import ProjectWorkspace  # noqa: E402

PLAN_DIR = ROOT / "f17_audit" / "plans"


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
        raise SystemExit(f"unknown domain {domain!r}")
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv):
    if len(argv) < 2:
        print("domain required")
        return 2
    domain = argv[1]
    data = fixture(domain)
    plan = validate_plan(
        {
            "project_name": f"F18 {data['title']}",
            "resources": data["resources"],
            "backend_tasks": ["Implement the REST API"],
            "frontend_tasks": ["Implement the interface"],
        },
        data["request"],
    )
    contract = contract_from_plan(plan)
    workspace = ProjectWorkspace(contract.project_name)
    root = workspace.root
    generator = DomainTemplateGeneratorAgent()
    generator.generate_backend(workspace, contract)
    generator.generate_frontend(workspace, contract)
    errors = validate_domain_conformance(root, contract)
    print(f"DOMAIN CHECK {domain}: {'OK' if not errors else errors}")
    (Path("scenario_trace.json")).write_text(
        json.dumps(
            {
                "domain": domain,
                "request": data["request"],
                "project_name": contract.project_name,
                "plan": plan,
                "contract_errors": errors,
                "resources": [resource.name for resource in contract.resources],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (Path("generation.ok")).write_text("1\n", encoding="utf-8")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
