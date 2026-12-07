"""Deterministic validation for generated projects."""

from pathlib import Path
import json
import re
import shutil
import subprocess
import sys

from core.requirements import normalize_requirements

REQUIRED_FIELDS = ("id", "title", "description", "completed", "created_at")
# A cold dependency install is slow but not a code defect; a build is not.
INSTALL_TIMEOUT = 900
IMPORT_RE = re.compile(
    r"""(?:^|\n)\s*import\s+(?:[\w{},*\s]+?\s+from\s+)?["'](\.{1,2}/[^"']+)["']"""
)


def _as_text(value):
    if not value:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "ignore")
    return str(value)


class ProjectValidatorAgent:
    def __init__(self):
        self.last_error = None

    def _fail(self, scope, message):
        self.last_error = f"[{scope}] {message.strip()}"
        return False

    @staticmethod
    def classify_error(message):
        text = (message or "").lower()
        if "requirements" in text or "no matching distribution" in text or "modulenotfounderror" in text:
            return "DEPENDENCY_ERROR"
        if "migrat" in text:
            return "MIGRATION_ERROR"
        if "syntax error" in text or "transform failed" in text:
            return "SYNTAX_ERROR"
        if "package.json" in text or "npm error" in text:
            return "PACKAGE_JSON_ERROR"
        if "npm run build" in text or "vite" in text or "build failed" in text or "[build]" in text:
            return "NPM_BUILD_ERROR"
        if "no such file" in text or "missing" in text:
            return "MISSING_FILE"
        if "[contract]" in text or "contract" in text:
            return "CONTRACT_ERROR"
        if "django" in text or "manage.py" in text or "test" in text:
            return "DJANGO_CHECK_ERROR"
        return "VALIDATION_ERROR"

    @staticmethod
    def _source_scope(backend: Path, output: str, default: str):
        """Point repairs at the last generated source file in a traceback."""
        for filename in reversed(re.findall(r'File "([^"]+)"', output or "")):
            try:
                relative = Path(filename).resolve().relative_to(backend.parent.resolve())
            except (OSError, ValueError):
                continue
            if relative.suffix in {".py", ".js", ".jsx", ".json"}:
                return relative.as_posix()
        return default

    @staticmethod
    def frontend_source_from_error(output: str):
        """Map a Vite/esbuild error to the frontend file that should be repaired."""
        candidates = re.findall(r"(?:^|[\s(])((?:frontend/)?(?:src|components)/[\w./-]+\.(?:jsx?|css))", output or "")
        for candidate in reversed(candidates):
            return candidate if candidate.startswith("frontend/") else f"frontend/{candidate}"
        return None

    @staticmethod
    def _command(command, cwd, timeout=180):
        # Dependency installs are allowed far more time than a build: a cold
        # npm/pip cache legitimately takes minutes, and killing the install
        # reported a harness timeout as if the generated code were wrong.
        try:
            return subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as error:
            return type("Result", (), {"returncode": 124, "stdout": _as_text(error.stdout), "stderr": f"Command timed out after {timeout} seconds: {' '.join(command)}"})()
        except OSError as error:
            return type("Result", (), {"returncode": 1, "stdout": "", "stderr": str(error)})()

    @staticmethod
    def _failure_details(command, result):
        output = (result.stderr or result.stdout or "no command output").strip()
        return f"Command: {' '.join(command)}\nExit code: {result.returncode}\n{output}"

    def _django(self, backend: Path, args):
        return self._command([sys.executable] + list(args), backend)

    def _django_failure(self, backend: Path, args, result):
        output = result.stderr or result.stdout
        return self._fail(self._source_scope(backend, output, "backend/manage.py"), output)

    def check_requirements(self, requirements_file: Path):
        if not requirements_file.exists():
            return self._fail("backend/requirements.txt", "requirements.txt missing")
        try:
            normalized = normalize_requirements(requirements_file.read_text(encoding="utf-8"))
        except ValueError as error:
            return self._fail("backend/requirements.txt", str(error))
        # A valid file must already be normalized. This catches aliases before
        # pip sees them and gives the deterministic repair path a precise error.
        if requirements_file.read_text(encoding="utf-8") != normalized:
            return self._fail("backend/requirements.txt", "requirements.txt is not normalized")
        return True

    def validate_backend(self, project_root):
        backend = Path(project_root) / "backend"
        if not backend.exists():
            return self._fail("backend", "backend folder missing")
        if not self.check_requirements(backend / "requirements.txt"):
            return False
        install = self._command(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            backend,
            timeout=INSTALL_TIMEOUT,
        )
        if install.returncode:
            return self._fail("backend/dependencies", install.stderr or install.stdout)

        check = self._django(backend, ["manage.py", "check"])
        if check.returncode:
            return self._django_failure(backend, ["manage.py", "check"], check)

        # The generated migration must exactly describe the models. Django's
        # own detection is stricter than any static comparison we could write.
        pending = self._django(backend, ["manage.py", "makemigrations", "--check", "--dry-run"])
        if pending.returncode:
            output = (pending.stdout or "") + (pending.stderr or "")
            return self._fail("backend/migrations", "models and migrations disagree\n" + output)

        migrate = self._django(backend, ["manage.py", "migrate", "--noinput"])
        if migrate.returncode:
            return self._fail("backend/migrations", (migrate.stdout or "") + (migrate.stderr or ""))

        migrate_check = self._django(backend, ["manage.py", "migrate", "--check"])
        if migrate_check.returncode:
            return self._fail("backend/migrations", (migrate_check.stdout or "") + (migrate_check.stderr or ""))

        tests = self._django(backend, ["manage.py", "test"])
        if tests.returncode:
            return self._fail(self._source_scope(backend, (tests.stderr or "") + (tests.stdout or ""), "backend/apps"), (tests.stderr or "") + (tests.stdout or ""))
        return True

    def validate_frontend(self, project_root):
        frontend = Path(project_root) / "frontend"
        package_json = frontend / "package.json"
        if not frontend.exists():
            return self._fail("frontend", "frontend folder missing")
        if not package_json.exists():
            return self._fail("frontend/package.json", "package.json missing")
        try:
            manifest = json.loads(package_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            return self._fail("frontend/package.json", f"invalid package.json: {error}")
        scripts = manifest.get("scripts")
        if not isinstance(scripts, dict) or not isinstance(scripts.get("build"), str):
            return self._fail("frontend/package.json", "package.json must define a build script")
        if not self.check_frontend_imports(frontend):
            return False
        npm = shutil.which("npm")
        if not npm:
            return self._fail("frontend", "npm is not available; cannot run frontend build")
        print(f"Frontend directory: {frontend}")
        # Install only when dependencies are present and usable; then always run
        # the real build. A partial or interrupted install leaves node_modules
        # behind without the build tool, which surfaced as a repeated build
        # exit 2 on later runs. The build tool is the cheapest proof the
        # install completed.
        if not self._dependencies_installed(frontend):
            print("Checking frontend dependencies: npm install")
            # --prefer-offline keeps repeated runs fast while still resolving
            # anything the local cache does not have.
            install_command = [npm, "install", "--no-audit", "--no-fund", "--prefer-offline"]
            install = self._command(install_command, frontend, timeout=INSTALL_TIMEOUT)
            if install.returncode:
                return self._fail("frontend/dependencies", self._failure_details(install_command, install))
            print("Frontend dependency installation passed.")
        else:
            print("Frontend dependencies already available.")
        print("Running frontend build: npm run build")
        build = self._command([npm, "run", "build"], frontend)
        print(f"Frontend build exit code: {build.returncode}")
        if build.returncode:
            return self._fail("frontend/build", self._failure_details([npm, "run", "build"], build))
        print("Frontend validation passed.")
        return True

    @staticmethod
    def _dependencies_installed(frontend: Path):
        modules = frontend / "node_modules"
        if not modules.is_dir():
            return False
        return shutil.which("vite", path=str(modules / ".bin")) is not None

    def check_frontend_imports(self, frontend: Path):
        """Every relative import must resolve, so a broken import fails fast."""
        source_root = frontend / "src"
        if not source_root.exists():
            return self._fail("frontend/src", "src folder missing")
        for source in source_root.rglob("*"):
            if source.suffix not in {".js", ".jsx"}:
                continue
            # Always report workspace-relative paths so a repair writes the
            # file the writer expects instead of a path it must reject.
            relative = f"frontend/{source.relative_to(frontend).as_posix()}"
            try:
                content = source.read_text(encoding="utf-8")
            except OSError as error:
                return self._fail(relative, f"cannot read file: {error}")
            for target in IMPORT_RE.findall(content):
                if not self._resolve_import(source, target):
                    return self._fail(relative, f"import resolves to a missing file: {target}")
        return True

    @staticmethod
    def _resolve_import(source: Path, target: str):
        base = (source.parent / target).resolve()
        candidates = [base, base.with_suffix(".js"), base.with_suffix(".jsx"), base / "index.js", base / "index.jsx"]
        return any(candidate.is_file() for candidate in candidates)

    @staticmethod
    def _backend_resource(backend: Path):
        apps = backend / "apps"
        if not apps.is_dir():
            return None
        names = [
            entry.name
            for entry in apps.iterdir()
            if entry.is_dir() and entry.name != "__pycache__" and (entry / "models.py").exists()
        ]
        return names[0] if len(names) == 1 else None

    @staticmethod
    def _component_contract(resource):
        """Component prop API shared by the scaffold and any model rewrite."""
        name = "".join(part.capitalize() for part in str(resource).split("_") if part) or "Item"
        return {
            f"{name}Form": ("App.jsx", ("onCreate",)),
            f"{name}List": ("App.jsx", ("items", "onToggle", "onUpdate", "onDelete")),
            f"{name}Item": (f"components/{name}List.jsx", ("item", "onToggle", "onUpdate", "onDelete")),
        }

    def check_app_shell(self, project_root, require_error_surface=True, contract=None):
        """The shell must be the shared one, not merely a styled page.

        Two levels, because two kinds of project share this check:

        * without a contract (the single-resource scaffold) the original checks
          apply: the stylesheet import, an ``<h1>`` and the error surface;
        * with a contract (every domain project) the canonical shell from
          ``agents.frontend_shell`` is required as well: one ``main.app`` root,
          the ``nav.tabs`` row, one page gated at a time, an active tab marked
          ``aria-current`` and a control that switches to every page.

        Neither level proves that navigation works. Only the F19 browser cases
        do that; this check exists so a structurally wrong shell fails before a
        build and before a user sees it.
        """
        src = Path(project_root) / "frontend" / "src"
        if not (src / "App.css").exists() or not (src / "App.jsx").exists():
            return True
        app_source = (src / "App.jsx").read_text(encoding="utf-8")
        if "./App.css" not in app_source:
            return self._fail("contract", "frontend/src/App.jsx must import ./App.css so the interface is styled")
        if "<h1" not in app_source:
            return self._fail("contract", "frontend/src/App.jsx must render a page heading (<h1>) for the interface")
        if require_error_surface and 'role="alert"' not in app_source:
            return self._fail("contract", "frontend/src/App.jsx must surface request errors in a role=\"alert\" element")
        if contract is not None and len(getattr(contract, "resources", []) or []) > 1:
            # A multi-resource application must render the shared shell and get
            # its page copy from appConfig.js. The single-resource template path
            # is unchanged: it has no pages to hide.
            from agents.frontend_shell import app_config_errors, canonical_shell_errors

            problems = canonical_shell_errors(app_source, contract)
            if problems:
                return self._fail("contract", problems[0])
            config = src / "appConfig.js"
            if not config.exists():
                return self._fail(
                    "contract",
                    "frontend/src/appConfig.js is missing, so the page copy has no source",
                )
            config_problems = app_config_errors(config.read_text(encoding="utf-8"), contract)
            if config_problems:
                return self._fail("contract", config_problems[0])
        return True

    def check_component_props(self, project_root, resource):
        """A JSX build cannot catch a component used with the wrong props."""
        src = Path(project_root) / "frontend" / "src"
        for component, (host, props) in self._component_contract(resource).items():
            if not (src / "components" / f"{component}.jsx").exists():
                continue
            host_file = src / host
            if not host_file.exists():
                return self._fail("contract", f"{host} is missing, so {component} is never used")
            source = host_file.read_text(encoding="utf-8")
            match = re.search(rf"<{component}\b([^>]*)>", source)
            if not match:
                continue
            attributes = set(re.findall(r"([A-Za-z_][\w]*)\s*=", match.group(1)))
            missing = [prop for prop in props if prop not in attributes]
            if missing:
                return self._fail(
                    "contract",
                    f"frontend/src/{host} renders <{component}> without the required prop(s): {', '.join(missing)}",
                )
        return True

    def validate_contract(self, project_root, resource=None):
        """The frontend and backend must agree on paths and field names."""
        root = Path(project_root)
        backend = root / "backend"
        frontend = root / "frontend"
        detected = self._backend_resource(backend)
        if not detected:
            return self._fail("contract", "could not identify exactly one backend resource app")
        if resource and resource != detected:
            return self._fail("contract", f"planned resource '{resource}' does not match backend app '{detected}'")
        resource = detected
        config_urls = (backend / "config" / "urls.py").read_text(encoding="utf-8") if (backend / "config" / "urls.py").exists() else ""
        api_paths = re.findall(r"api/([A-Za-z0-9_]+)/", config_urls)
        if api_paths != [resource]:
            return self._fail("contract", f"config/urls.py must expose exactly /api/{resource}/ (found {api_paths or 'nothing'})")
        app_urls_file = backend / "apps" / resource / "urls.py"
        app_urls = app_urls_file.read_text(encoding="utf-8") if app_urls_file.exists() else ""
        if 'router.register("",' not in app_urls:
            return self._fail("contract", "apps/{}/urls.py must register the viewset at the API root".format(resource))
        serializers_file = backend / "apps" / resource / "serializers.py"
        serializers = serializers_file.read_text(encoding="utf-8") if serializers_file.exists() else ""
        missing = [field for field in REQUIRED_FIELDS if f'"{field}"' not in serializers]
        if missing:
            return self._fail("contract", f"serializer is missing fields: {', '.join(missing)}")

        api_file = frontend / "src" / "api.js"
        if not api_file.exists():
            return self._fail("contract", "frontend/src/api.js is missing, so the frontend cannot call the API")
        api_source = api_file.read_text(encoding="utf-8")
        if f"/{resource}/" not in api_source:
            return self._fail("contract", f"frontend/src/api.js must call /api/{resource}/")
        if "API_BASE" not in api_source:
            return self._fail("contract", "frontend/src/api.js must use the API_BASE configuration")
        if not re.search(r"method:\s*[\"'](POST|PATCH|PUT)[\"']", api_source):
            return self._fail("contract", "frontend/src/api.js must create or update records with POST/PATCH")
        if "DELETE" not in api_source:
            return self._fail("contract", "frontend/src/api.js must delete records with DELETE")
        frontend_source = "\n".join(
            source.read_text(encoding="utf-8", errors="ignore")
            for source in (frontend / "src").rglob("*")
            if source.suffix in {".js", ".jsx"}
        )
        for field in ("title", "description", "completed"):
            if field not in frontend_source:
                return self._fail("contract", f"frontend payload must use the backend field '{field}'")

        app_file = frontend / "src" / "App.jsx"
        app_source = app_file.read_text(encoding="utf-8") if app_file.exists() else ""
        if './api.js' not in app_source and '"./api.js"' not in app_source and "'./api.js'" not in app_source:
            return self._fail("contract", "frontend/src/App.jsx must use the shared API client (./api.js)")
        if not self.check_app_shell(project_root):
            return False
        return self.check_component_props(project_root, resource)

    def validate_contract_domain(self, project_root, contract, targets=None):
        """The generated files must implement the approved domain contract."""
        from agents.domain_validator import validate_domain_conformance

        areas = set(targets or {"backend", "frontend"})
        errors = validate_domain_conformance(project_root, contract, areas)
        if errors:
            return self._fail("conformance", "; ".join(errors[:6]))
        return True

    def validate(self, project_root, targets=("backend", "frontend"), resource=None, contract=None):
        self.last_error = None
        targets = set(targets)
        if "backend" in targets and not self.validate_backend(project_root):
            return False
        if "frontend" in targets and not self.validate_frontend(project_root):
            return False
        if "frontend" in targets and contract is not None:
            # F20: a domain project's shell is checked whatever the target set
            # is, so a full-stack run cannot skip the structural shell rules.
            if not self.check_app_shell(project_root, contract=contract):
                return False
        elif "frontend" in targets and "backend" not in targets:
            if not self.check_app_shell(project_root, require_error_surface=False):
                return False
            if resource and not self.check_component_props(project_root, resource):
                return False
        if "backend" in targets and contract is not None:
            # Plan conformance is checked even for backend-only projects: a
            # generic CRUD app must never pass as a domain implementation.
            if not self.validate_contract_domain(project_root, contract, targets):
                return False
        if {"backend", "frontend"}.issubset(targets):
            if contract is not None:
                if not self.validate_contract_domain(project_root, contract, targets):
                    return False
            elif not self.validate_contract(project_root, resource):
                return False
        return True
