"""Independent frontend verification for the audit scenarios.

For every generated project this script:
  * runs `npm install` and `npm run build` and records exit codes,
  * checks that the files the planner promised actually exist,
  * resolves every relative import and named/default export,
  * compares the API client contract with the Django URL configuration,
  * checks that every backend model field is represented in its form,
  * scans for hardcoded Todo/task assumptions.

Results are written to audit/logs/frontend_<scenario>.json (plus a combined
audit/logs/frontend_all.log).  No production file is touched.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "audit"
LOGS = AUDIT / "logs"
GENERATED = AUDIT / "generated_outputs"
SCENARIOS = ["appointment", "expense", "library", "project", "learning", "restaurant"]

IGNORED_APPS = {"__init__", "__pycache__", "migrations"}


def run(cmd, cwd, timeout=300):
    try:
        proc = subprocess.run(
            cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
            shell=isinstance(cmd, str),
        )
        return proc.returncode, (proc.stdout or "")[-3000:], (proc.stderr or "")[-3000:]
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout}s"
    except OSError as error:
        return 127, "", str(error)


def project_dir(scenario):
    base = GENERATED / scenario / "output"
    if not base.is_dir():
        return None
    dirs = [item for item in base.iterdir() if item.is_dir()]
    return dirs[0] if dirs else None


def resources(backend):
    apps = backend / "apps"
    if not apps.is_dir():
        return []
    return sorted(
        item.name for item in apps.iterdir()
        if item.is_dir() and item.name not in IGNORED_APPS and not item.name.startswith("__")
    )


def url_prefixes(backend, names):
    """Map resource -> URL prefix declared in config/urls.py (include target)."""
    prefixes = {}
    config = backend / "config" / "urls.py"
    if config.exists():
        text = config.read_text(encoding="utf-8", errors="ignore")
        for path, module in re.findall(
            r'path\(\s*["\']([^"\']+)["\']\s*,\s*include\(\s*["\']apps\.([\w]+)\.urls["\']',
            text,
        ):
            prefixes[module] = re.sub(r"^api/", "", path.strip("/"))
    for name in names:
        if name in prefixes:
            continue
        urls = backend / "apps" / name / "urls.py"
        if not urls.exists():
            continue
        match = re.search(r'register\(\s*r?["\']([^"\']+)["\']', urls.read_text(encoding="utf-8", errors="ignore"))
        if match and match.group(1):
            prefixes[name] = match.group(1)
    return prefixes


def model_fields(backend, name):
    models = backend / "apps" / name / "models.py"
    if not models.exists():
        return []
    text = models.read_text(encoding="utf-8", errors="ignore")
    body = text.split("class ", 1)[-1]
    fields = []
    for line in body.splitlines():
        match = re.match(r"\s{4}(\w+)\s*=\s*models\.(\w+)", line)
        if match:
            if "auto_now" in line:
                continue
            fields.append((match.group(1), match.group(2)))
    return fields


IMPORT_RE = re.compile(
    r"import\s+(?:(?P<default>[\w$]+)\s*,?\s*)?(?:\{(?P<named>[^}]*)\})?\s*from\s*[\"'](?P<path>[^\"']+)[\"']"
)


def resolve(base, spec):
    if not spec.startswith("."):
        return None
    target = (base.parent / spec).resolve()
    for candidate in (target, Path(str(target) + ".jsx"), Path(str(target) + ".js"), Path(str(target) + ".css")):
        if candidate.is_file():
            return candidate
    return None


def exports_of(path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    default_export = bool(re.search(r"export\s+default", text))
    named = set(re.findall(r"export\s+(?:async\s+)?(?:function|const|let|var|class)\s+(\w+)", text))
    named |= set(re.findall(r"export\s*\{([^}]*)\}", text) and [] or [])
    for group in re.findall(r"export\s*\{([^}]*)\}", text):
        for piece in group.split(","):
            piece = piece.strip()
            if not piece:
                continue
            named.add(piece.split(" as ")[-1].strip())
    return default_export, named


def check_imports(frontend):
    problems = []
    src = frontend / "src"
    files = [item for item in src.rglob("*") if item.suffix in {".js", ".jsx"}]
    for file in files:
        text = file.read_text(encoding="utf-8", errors="ignore")
        for match in IMPORT_RE.finditer(text):
            spec = match.group("path")
            if not spec.startswith("."):
                continue
            target = resolve(file, spec)
            if target is None:
                problems.append(f"{file.relative_to(frontend)}: unresolved import '{spec}'")
                continue
            if target.suffix == ".css":
                continue
            default_export, named = exports_of(target)
            if match.group("default") and not default_export:
                problems.append(
                    f"{file.relative_to(frontend)}: '{spec}' has no default export"
                )
            for name in (match.group("named") or "").split(","):
                name = name.strip()
                if name and name not in named:
                    problems.append(
                        f"{file.relative_to(frontend)}: '{name}' not exported by '{spec}'"
                    )
    return problems, len(files)


def api_contract(frontend, backend, names):
    problems = []
    api = frontend / "src" / "api.js"
    if not api.exists():
        return ["frontend/src/api.js missing"], {}
    text = api.read_text(encoding="utf-8", errors="ignore")
    prefixes = url_prefixes(backend, names)
    urls = re.findall(r"const\s+(\w+)_URL\s*=\s*`\$\{API_BASE\}([^`]*)`", text, re.I)
    urls = {key.lower(): value for key, value in urls}
    for name in names:
        prefix = prefixes.get(name)
        if prefix is None:
            problems.append(f"backend app '{name}' has no router register() prefix")
            continue
        if name.lower() not in urls:
            problems.append(f"api.js has no URL constant for '{name}'")
        elif urls[name.lower()].strip("/") != prefix.strip("/"):
            problems.append(
                f"api.js URL for '{name}' is '{urls[name.lower()]}' but router uses '/{prefix}/'"
            )
        for verb in ("list", "create", "update", "delete"):
            camel = verb + "".join(part.capitalize() for part in name.split("_"))
            if f"export function {camel}(" in text:
                continue
            if any(
                _stem(match) == _stem(name)
                for match in re.findall(rf"export function {verb}([A-Z]\w*)\(", text)
            ):
                continue
            problems.append(f"api.js missing {verb} helper for '{name}'")
    return problems, urls


def _stem(value):
    value = value.lower().replace("_", "")
    if value.endswith("ies"):
        return value[:-3] + "y"
    return value.rstrip("s")


def form_coverage(frontend, backend, names):
    problems = []
    for name in names:
        pascal = "".join(part.capitalize() for part in name.split("_"))
        form = frontend / "src" / "components" / f"{pascal}Form.jsx"
        if not form.exists():
            problems.append(f"missing {form.name}")
            continue
        text = form.read_text(encoding="utf-8", errors="ignore")
        for field, kind in model_fields(backend, name):
            if kind == "AutoField":
                continue
            if not re.search(rf"\b{re.escape(field)}\b", text):
                problems.append(f"{form.name}: backend field '{field}' not present in the form")
    return problems


def todo_scan(frontend):
    """Flag Todo residue, but not a quoted enum value such as status 'todo'."""
    hits = []
    for file in (frontend / "src").rglob("*"):
        if file.suffix not in {".js", ".jsx", ".css"}:
            continue
        for number, line in enumerate(file.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if re.search(r"""value=["']todo["']""", line):
                # A declared enum value rendered as an <option>, not Todo residue.
                continue
            if re.search(r"(?<![\"'])\btodos?\b(?![\"'])", line, re.I):
                hits.append(f"{file.relative_to(frontend)}:{number}: {line.strip()[:120]}")
    return hits


def component_roles(frontend, names):
    """A List component must consume `items`; an Item component must consume `item`."""
    problems = []
    for name in names:
        pascal = "".join(part.capitalize() for part in name.split("_"))
        for suffix, expected in (("List", "items"), ("Item", "item")):
            path = frontend / "src" / "components" / f"{pascal}{suffix}.jsx"
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            pattern = "export default function " + pascal + suffix + r"\(\{([^}]*)\}"
            signature = re.search(pattern, text)
            if not signature:
                problems.append(f"{path.name}: no default component signature found")
                continue
            params = [part.split(":")[0].strip() for part in signature.group(1).split(",")]
            other = "item" if expected == "items" else "items"
            if expected not in params and other in params:
                problems.append(
                    f"{path.name} is used as a {suffix.lower()} but consumes '{other}' "
                    f"({', '.join(params)})"
                )
    return problems


def check_scenario(scenario, install=True):
    project = project_dir(scenario)
    result = {"scenario": scenario, "project": str(project) if project else None, "checks": []}

    def record(name, status, detail=""):
        result["checks"].append({"name": name, "status": status, "detail": detail})

    if project is None:
        record("project exists", "FAIL", "no generated output directory")
        return result
    frontend, backend = project / "frontend", project / "backend"
    if not frontend.is_dir():
        record("frontend exists", "FAIL", "no frontend directory")
        return result

    names = resources(backend)
    record("resources discovered", "PASS" if names else "FAIL", ", ".join(names))

    if install:
        code, out, err = run("npm install --no-audit --no-fund --prefer-offline", frontend)
        record("npm install", "PASS" if code == 0 else "FAIL", f"exit={code} {err.strip()[-300:]}")
    code, out, err = run("npm run build", frontend, timeout=300)
    dist = frontend / "dist" / "index.html"
    record(
        "npm run build",
        "PASS" if code == 0 and dist.exists() else "FAIL",
        f"exit={code} dist/index.html={'yes' if dist.exists() else 'no'} {err.strip()[-300:]}",
    )

    for name in names:
        pascal = "".join(part.capitalize() for part in name.split("_"))
        expected = [
            frontend / "src" / "components" / f"{pascal}Form.jsx",
            frontend / "src" / "components" / f"{pascal}List.jsx",
            frontend / "src" / "components" / f"{pascal}Item.jsx",
            frontend / "src" / "pages" / f"{pascal}Page.jsx",
        ]
        missing = [item.name for item in expected if not item.exists()]
        record(f"page set ({name})", "PASS" if not missing else "FAIL", "missing: " + ", ".join(missing) if missing else "all four files")

    problems, files = check_imports(frontend)
    record("imports/exports resolve", "PASS" if not problems else "FAIL", f"{files} modules; " + "; ".join(problems[:6]))

    api_problems, urls = api_contract(frontend, backend, names)
    record("api.js matches backend routes", "PASS" if not api_problems else "FAIL", "; ".join(api_problems[:6]))

    coverage = form_coverage(frontend, backend, names)
    record("forms cover backend fields", "PASS" if not coverage else "FAIL", "; ".join(coverage[:8]))

    app = frontend / "src" / "App.jsx"
    app_text = app.read_text(encoding="utf-8", errors="ignore") if app.exists() else ""
    unwired = []
    for name in names:
        pascal = "".join(part.capitalize() for part in name.split("_"))
        if not re.search(rf"from\s+[\"']\./pages/{pascal}Page\.jsx[\"']", app_text):
            unwired.append(f"{pascal}Page not imported")
        elif name not in app_text:
            unwired.append(f"'{name}' not routed in App.jsx")
    record("all pages wired in App.jsx", "PASS" if not unwired else "FAIL", "; ".join(unwired[:6]))

    hits = todo_scan(frontend)
    record("no hardcoded Todo assumptions", "PASS" if not hits else "FAIL", "; ".join(hits[:5]))

    roles = component_roles(frontend, names)
    record("component roles match names", "PASS" if not roles else "FAIL", "; ".join(roles[:6]))
    return result


def main(selected):
    LOGS.mkdir(parents=True, exist_ok=True)
    all_results = []
    for scenario in selected:
        result = check_scenario(scenario)
        all_results.append(result)
        (LOGS / f"frontend_{scenario}.json").write_text(
            json.dumps(result, indent=2), encoding="utf-8"
        )
        print(f"===== {scenario}")
        for item in result["checks"]:
            print(f"  [{item['status']}] {item['name']}: {item['detail'][:220]}")
    (LOGS / "frontend_all.json").write_text(json.dumps(all_results, indent=2), encoding="utf-8")
    passed = sum(1 for item in all_results for check in item["checks"] if check["status"] == "PASS")
    failed = sum(1 for item in all_results for check in item["checks"] if check["status"] == "FAIL")
    print(f"\nTOTAL checks: {passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    args = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    sys.exit(main(args or SCENARIOS))
