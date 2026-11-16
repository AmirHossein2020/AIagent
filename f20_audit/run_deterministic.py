"""Regenerate the five deterministic domains through the F20 shell.

F18's generated projects are measurement artifacts and must not be rewritten in
place, so each domain is generated again into ``f20_audit/deterministic/<domain>``
from the same fixture the F18 run used. Only the frontend shell changed, so a
browser difference here is a difference in the shell and nothing else.

Usage:
    python f20_audit/run_deterministic.py [domain ...]
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agents.domain_generator import DomainTemplateGeneratorAgent  # noqa: E402
from agents.domain_validator import validate_domain_conformance  # noqa: E402
from agents.frontend_shell import canonical_shell_errors  # noqa: E402
from audit.scenarios import SCENARIOS  # noqa: E402
from core.domain import contract_from_plan  # noqa: E402
from core.project_contract import validate_plan  # noqa: E402
from core.project_workspace import ProjectWorkspace  # noqa: E402

OUTPUT = ROOT / "f20_audit" / "deterministic"
PLAN_DIR = ROOT / "f17_audit" / "plans"
DOMAINS = ("restaurant", "inventory", "appointment", "expense", "library")


def fixture_for(domain):
    """The same fixture F18 generated from: a scenario, else a saved plan."""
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


def generate(domain):
    fixture = fixture_for(domain)
    plan = validate_plan(
        {
            "project_name": f"F20 {fixture['title']}",
            "resources": fixture["resources"],
            "backend_tasks": ["Implement the REST API"],
            "frontend_tasks": ["Implement the interface"],
        },
        fixture["request"],
    )
    contract = contract_from_plan(plan)
    base = OUTPUT / domain
    # ProjectWorkspace always resolves to ./output/<name>; regenerate the same
    # source under the F20 audit directory by giving it that root directly.
    target = base / "output" / contract.project_name
    target.mkdir(parents=True, exist_ok=True)
    # Bypass the constructor: it would also create ./output/<name> in the repo
    # root, and this audit must write only under f20_audit/.
    workspace = ProjectWorkspace.__new__(ProjectWorkspace)
    workspace.root = target
    generator = DomainTemplateGeneratorAgent()
    generator.generate_backend(workspace, contract)
    generator.generate_frontend(workspace, contract)
    errors = validate_domain_conformance(target, contract)
    shell = (target / "frontend" / "src" / "App.jsx").read_text(encoding="utf-8")
    shell_errors = canonical_shell_errors(shell, contract)
    (base / "scenario_trace.json").write_text(
        json.dumps(
            {
                "domain": domain,
                "request": fixture["request"],
                "project_name": contract.project_name,
                "plan": plan,
                "contract_errors": errors,
                "shell_errors": shell_errors,
                "resources": [resource.name for resource in contract.resources],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"{domain}: {contract.project_name} contract={'OK' if not errors else errors} "
        f"shell={'OK' if not shell_errors else shell_errors}"
    )
    return not errors and not shell_errors


def main(argv):
    domains = argv[1:] or list(DOMAINS)
    results = {domain: generate(domain) for domain in domains}
    failed = [domain for domain, ok in results.items() if not ok]
    print(f"\nregenerated {len(results) - len(failed)}/{len(results)} domains")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
