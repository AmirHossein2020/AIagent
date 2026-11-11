"""Verify a generated project against an audit scenario's expected domain.

Usage: python audit/verify_domain.py <scenario-id> <project-root> [--json out.json]

Reports, per check, what was found in the generated source. It never edits the
project it inspects.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audit.scenarios import SCENARIOS  # noqa: E402

FIELD_LINE = re.compile(r"^\s{4}([a-z_][a-z0-9_]*)\s*=\s*models\.(\w+)\((.*)\)\s*$")
CLASS_LINE = re.compile(r"^class\s+([A-Za-z0-9_]+)\s*\(\s*models\.Model\s*\)", re.M)
FORBIDDEN = {"login", "register", "signup", "token", "auth", "user", "profile", "dashboard"}
RELATION_CLASSES = {"ForeignKey", "OneToOneField", "ManyToManyField"}


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def backend_apps(root):
    apps = {}
    base = Path(root) / "backend" / "apps"
    if not base.is_dir():
        return apps
    for directory in sorted(base.iterdir()):
        models = directory / "models.py"
        if not models.is_file():
            continue
        source = read(models)
        match = CLASS_LINE.search(source)
        fields = {}
        for line in source.splitlines():
            found = FIELD_LINE.match(line)
            if found:
                fields[found.group(1)] = (found.group(2), found.group(3))
        apps[directory.name] = {
            "model": match.group(1) if match else "",
            "fields": fields,
            "source": source,
        }
    return apps


def resolve(resource, apps):
    for actual, data in apps.items():
        candidates = {actual, actual.replace("_", ""), data["model"].lower()}
        if resource in candidates:
            return actual
    return None


def check(scenario_id, root):
    scenario = SCENARIOS[scenario_id]
    root = Path(root)
    apps = backend_apps(root)
    results = []

    def add(name, ok, detail):
        results.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    add("backend present", bool(apps), f"{len(apps)} app(s): {', '.join(sorted(apps)) or 'none'}")

    resolved = {}
    for expectation in scenario["expected"]["resources"]:
        names = [expectation["name"]] + expectation.get("synonyms", [])
        actual = next((resolve(name, apps) for name in names if resolve(name, apps)), None)
        resolved[expectation["name"]] = actual
        add(
            f"resource {expectation['name']}",
            actual is not None,
            f"matched app '{actual}'" if actual else f"no app among {sorted(apps)}",
        )
        if not actual:
            continue
        fields = apps[actual]["fields"]
        for field in expectation.get("fields", []):
            options = [field["name"]] + field.get("synonyms", [])
            found = next((name for name in options if name in fields), None)
            add(
                f"{expectation['name']}.{field['name']}",
                found is not None,
                f"field '{found}' ({fields[found][0]})" if found else f"missing; has {sorted(fields)}",
            )
        for relation in expectation.get("relations", []):
            target_app = resolved.get(relation["target"]) or resolve(relation["target"], apps)
            target_model = apps.get(target_app, {}).get("model", "")
            matches = [
                name
                for name, (cls, args) in fields.items()
                if cls in RELATION_CLASSES
                and (
                    (target_model and target_model in args)
                    or (target_app and f"'{target_app}." in args)
                    or (target_app and f'"{target_app}.' in args)
                )
            ]
            add(
                f"{expectation['name']} -> {relation['target']}",
                bool(matches),
                f"{matches[0]} -> {fields[matches[0]][0]}" if matches else "no relationship found",
            )

    for m2m in scenario["expected"].get("m2m", []):
        actual = resolved.get(m2m["resource"])
        target_app = resolved.get(m2m["target"])
        target_model = apps.get(target_app, {}).get("model", "")
        fields = apps.get(actual, {}).get("fields", {})
        found = [
            name
            for name, (cls, args) in fields.items()
            if cls == "ManyToManyField" and (target_model in args or not target_model)
        ]
        add(
            f"{m2m['resource']} <-> {m2m['target']} (M2M)",
            bool(found),
            f"{found[0]}({fields[found[0]][1][:40]})" if found else "no ManyToManyField",
        )

    # No Todo residue unless the scenario is about tasks.
    expected_fields = {
        field["name"]
        for resource in scenario["expected"]["resources"]
        for field in resource.get("fields", [])
    }
    if "completed" not in expected_fields:
        # Field-aware: a legitimate status choice value may be the word
        # "completed", so only a declared field counts as Todo residue.
        offenders = []
        for name, data in apps.items():
            if "completed" in data["fields"]:
                offenders.append(name)
            serializer = read(Path(root) / "backend" / "apps" / name / "serializers.py")
            declared = re.search(r"fields\s*=\s*\[(.*?)\]", serializer, re.S)
            if declared and re.search(r"[\"']completed[\"']", declared.group(1)):
                offenders.append(f"{name}/serializers.py")
        add(
            "no todo 'completed' field",
            not offenders,
            f"offenders: {offenders}" if offenders else "none (enum values ignored)",
        )

    forbidden = [name for name in apps if name in FORBIDDEN]
    add("no unrequested auth resources", not forbidden, f"found {forbidden}" if forbidden else "none")

    # Frontend surface.
    frontend = root / "frontend" / "src"
    api_source = read(frontend / "api.js")
    app_source = read(frontend / "App.jsx")
    pages_dir = frontend / "pages"
    for expectation in scenario["expected"]["resources"]:
        actual = resolved.get(expectation["name"])
        if not actual:
            continue
        model = apps[actual]["model"]
        pages = [path.name for path in pages_dir.glob("*.jsx")] if pages_dir.is_dir() else []
        page = next((name for name in pages if model in name), None)
        add(
            f"page for {expectation['name']}",
            page is not None,
            f"{page}" if page else f"no {model}* page among {pages}",
        )
        if page:
            add(
                f"{expectation['name']} page rendered",
                page in app_source,
                "referenced in App.jsx" if page in app_source else "App.jsx does not render it",
            )
        api_path = actual if actual.endswith("s") else (
            actual[:-1] + "ies" if actual.endswith("y") else actual + "s"
        )
        add(
            f"{expectation['name']} API path",
            f"/{api_path}/" in api_source,
            f"/{api_path}/" if f"/{api_path}/" in api_source else f"api.js lacks /{api_path}/",
        )
    add(
        "App.jsx uses the shared client",
        "./api.js" in app_source,
        "./api.js" if "./api.js" in app_source else "not imported",
    )
    add(
        "App.jsx imports only real exports",
        _imports_resolve(app_source, api_source),
        "imports resolve" if _imports_resolve(app_source, api_source) else "unresolved import",
    )
    return results


def _imports_resolve(app_source, api_source):
    exported = set(
        re.findall(r"export\s+(?:async\s+)?(?:function|const|let|class)\s+([A-Za-z_$][\w$]*)", api_source)
    )
    if re.search(r"export\s+default", api_source):
        exported.add("default")
    for statement in re.finditer(r"(?:^|;|\n)\s*import\s+([^;]*?)\s+from\s+['\"]\./api\.js['\"]", app_source):
        clause = statement.group(1)
        braced = re.search(r"\{([^}]*)\}", clause)
        if braced:
            for part in [item.strip() for item in braced.group(1).split(",") if item.strip()]:
                name = part.split(" as ")[-1].strip()
                if name not in exported:
                    return False
        default = re.sub(r"\{[^}]*\}", "", clause).strip().strip(",").strip()
        if default and "default" not in exported:
            return False
    return True


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    scenario_id, root = argv[1], argv[2]
    results = check(scenario_id, root)
    passed = sum(1 for item in results if item["status"] == "PASS")
    for item in results:
        print(f"[{item['status']}] {item['check']}: {item['detail']}")
    print(f"\n{passed}/{len(results)} domain checks passed for {scenario_id}")
    if "--json" in argv:
        target = Path(argv[argv.index("--json") + 1])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps({"scenario": scenario_id, "root": str(root), "checks": results}, indent=2),
            encoding="utf-8",
        )
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
