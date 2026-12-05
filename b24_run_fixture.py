"""Run one B2.4 controlled scenario through the real URL pipeline.

    python b24_run_fixture.py commerce

Fixture (real HTTP + SQLite) -> normal inspector (test loopback policy) -> plan ->
analysis -> decision -> contract draft -> owner approval -> seal -> generation.

The fixture is never the generated application, and nothing is approved until the
contract has been drafted and the test owner's records are validated by the real
approval API.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import b236_live  # noqa: E402
import b24_scenarios as S  # noqa: E402
from b236_fixture_inspection import inspect_fixture  # noqa: E402
from b24_fixture_site import FixtureSite  # noqa: E402
from fullstack import contract as C  # noqa: E402
from fullstack import operations as O  # noqa: E402
from fullstack.from_url import url_to_application  # noqa: E402


def run(name, output_root="output/b24", max_pages=4):
    scenario = S.SCENARIOS[name]
    audit = ROOT / "b24_audit" / ("fixture_" + name)
    audit.mkdir(parents=True, exist_ok=True)
    (audit / "inspection").mkdir(parents=True, exist_ok=True)
    site = FixtureSite(scenario, audit / "fixture").migrate().start()
    summary = {"scenario": name, "resource": scenario["resource"]}
    try:
        inspection_path, inspection = inspect_fixture(site, audit, max_pages=max_pages)
        summary["pages"] = [page.url for page in inspection.pages]
        summary["inspection_path"] = str(inspection_path)

        observations = S.exercise(scenario, site)
        summary["observations"] = [entry["operation_id"] for entry in observations]

        target = ROOT / output_root / ("B24 {} {}".format(scenario["title"], scenario["label"]))
        first = url_to_application(
            url=str(inspection_path),
            audit_dir=audit,
            target=target,
            facts=S.facts(scenario),
            observations=observations,
        )
        summary["draft"] = first.to_dict()
        summary["final"] = None
        if first.code == "blocked.missing_approved_schema":
            contract = C.read_contract(audit)
            evidence = O.read_evidence(audit)
            approvals = S.approvals_for(contract, evidence)
            summary["contract"] = {
                "contract_id": contract["contract_id"],
                "resources": [resource["name"] for resource in contract["resources"]],
                "fields": {
                    resource["name"]: [field["name"] for field in resource["fields"]]
                    for resource in contract["resources"]
                },
                "access": {
                    resource["name"]: resource["access"] for resource in contract["resources"]
                },
                "workflows": [workflow["id"] for workflow in contract.get("workflows") or []],
            }
            summary["approval_types"] = [entry["type"] for entry in approvals]
            final = url_to_application(
                url=str(inspection_path),
                audit_dir=audit,
                target=target,
                facts=S.facts(scenario),
                observations=observations,
                owner_approvals=approvals,
            )
            summary["final"] = final.to_dict()
            summary["target"] = str(target)
            summary["generated"] = (target / "backend" / "manage.py").is_file()
        b236_live.write_journal(audit, url=site.base_url)
    finally:
        site.stop()
    S.write_json(audit / "b24_scenario_summary.json", summary)
    return summary


if __name__ == "__main__":
    result = run(sys.argv[1])
    print(json.dumps(result, indent=2)[:5000])
