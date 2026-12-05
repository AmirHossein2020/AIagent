import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import b24_scenarios as S
from b236_fixture_inspection import inspect_fixture
from b24_fixture_site import FixtureSite
from site_semantics import analyze, decide

name = sys.argv[1] if len(sys.argv) > 1 else "commerce"
scenario = S.SCENARIOS[name]
out = Path("D:/Temp/b24/probe/" + name)
site = FixtureSite(scenario, out / "fixture").migrate()
site.scenario = dict(scenario)
site.start()
try:
    path, result = inspect_fixture(site, out)
    inspection = json.loads(Path(path).read_text(encoding="utf-8"))
    from site_spec import build_spec
    from website_plan import adapt

    spec = build_spec(inspection)
    plan = adapt(spec)
    analysis = analyze(plan)
    decision = decide(analysis)
    print("pages", [page.url for page in result.pages])
    for resource in plan.get("resources") or []:
        print("PLAN", resource["name"], [f["name"] + ":" + f["type"] for f in resource.get("fields") or []])
    print("forms", json.dumps(inspection.get("structure", {}).get("forms"))[:600])
    print("entities", [(e.get("name"), e.get("classification"), [f.get("name") for f in e.get("fields") or []], bool(any((e.get("write_evidence") or {}).values()))) for e in analysis.get("entities") or []])
    print("caps", [(c.get("id"), c.get("classification")) for c in analysis.get("capabilities") or []])
    print("intent", analysis.get("intent"))
    print("DECISION", decision.get("architecture"), decision.get("decision_state"), decision.get("rule_id"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "decision.json").write_text(json.dumps(decision, indent=2), encoding="utf-8")
finally:
    site.stop()
