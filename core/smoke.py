"""Post-generation runtime integration smoke tests.

Validation proves a project builds; this module proves it runs. Everything is
derived from the generated project's own contract (URLs, serializer fields,
model field types), so no resource name or field is hardcoded here.

Isolation rules:
  * Django runs against a throwaway SQLite database in a temporary directory.
  * No generated project file is edited or deleted.
  * Only the subprocesses started here are stopped, by PID.
"""

from dataclasses import dataclass, field
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ADDRESS_IN_USE_MARKERS = (
    "address already in use",
    "eaddrinuse",
    "that port is already in use",
    "only one usage of each socket address",
)

FIELD_KINDS = (
    ("BooleanField", "bool"),
    ("BigIntegerField", "int"),
    ("SmallIntegerField", "int"),
    ("PositiveSmallIntegerField", "int"),
    ("PositiveIntegerField", "int"),
    ("IntegerField", "int"),
    ("FloatField", "float"),
    ("DecimalField", "float"),
    ("DateTimeField", "datetime"),
    ("DateField", "datetime"),
    ("CharField", "str"),
    ("TextField", "str"),
    ("SlugField", "str"),
    ("EmailField", "str"),
    ("URLField", "str"),
)

MODEL_FIELD_RE = re.compile(
    r"^\s{4}([a-z_][a-z0-9_]*)\s*=\s*models\.(\w+)\((.*)\)\s*$"
)


class ContractError(ValueError):
    """The generated project does not expose a usable API contract."""


@dataclass
class FieldSpec:
    name: str
    kind: str
    required: bool = False
    writable: bool = True


@dataclass
class ProjectContract:
    resource: str
    app: str
    api_path: str
    fields: list = field(default_factory=list)

    @property
    def collection_path(self):
        return f"/{self.api_path}/"

    def detail_path(self, pk):
        return f"/{self.api_path}/{pk}/"

    @property
    def writable_fields(self):
        return [spec for spec in self.fields if spec.writable]

    @property
    def required_fields(self):
        return [spec for spec in self.fields if spec.writable and spec.required]

    @staticmethod
    def _value(spec, marker):
        if spec.kind == "bool":
            return False
        if spec.kind == "int":
            return 7
        if spec.kind == "float":
            return 7.5
        if spec.kind == "datetime":
            return "2024-01-01T00:00:00Z"
        return f"Smoke {marker}"

    def payload(self, marker="test"):
        return {spec.name: self._value(spec, marker) for spec in self.writable_fields}

    def required_payload(self):
        return {spec.name: self._value(spec, "required") for spec in self.required_fields}

    def partial_update(self):
        """A single-field change the API must persist."""
        for spec in self.writable_fields:
            if spec.kind == "str":
                return spec.name, "Smoke updated"
        for spec in self.writable_fields:
            if spec.kind == "bool":
                return spec.name, True
        for spec in self.writable_fields:
            if spec.kind in {"int", "float"}:
                return spec.name, 42
        return None


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def _kind_for(field_class):
    for marker, kind in FIELD_KINDS:
        if marker in field_class:
            return kind
    return "str"


def load_contract(project_root):
    """Derive the API contract from the generated backend source."""
    backend = Path(project_root) / "backend"
    urls = _read(backend / "config" / "urls.py")
    api_match = re.search(r"""path\(\s*["']api/([^"']+)/["']""", urls)
    if not api_match:
        raise ContractError("config/urls.py does not expose an api/<resource>/ path")
    resource = api_match.group(1)
    include_match = re.search(r"""include\(\s*["']apps\.([A-Za-z0-9_]+)\.urls["']""", urls)
    if not include_match:
        raise ContractError("config/urls.py does not include an apps.<app>.urls module")
    app = include_match.group(1)

    app_dir = backend / "apps" / app
    serializers = _read(app_dir / "serializers.py")
    models = _read(app_dir / "models.py")
    if not serializers:
        raise ContractError(f"apps/{app}/serializers.py is missing")

    fields_match = re.search(r"fields\s*=\s*\[(.*?)\]", serializers, re.S)
    if not fields_match:
        raise ContractError("the serializer does not declare a fields list")
    names = re.findall(r"""["']([A-Za-z0-9_]+)["']""", fields_match.group(1))
    if not names:
        raise ContractError("the serializer fields list is empty")

    read_only_match = re.search(r"read_only_fields\s*=\s*\[(.*?)\]", serializers, re.S)
    read_only = set(re.findall(r"""["']([A-Za-z0-9_]+)["']""", read_only_match.group(1))) if read_only_match else set()

    model_fields = {}
    for line in models.splitlines():
        match = MODEL_FIELD_RE.match(line)
        if match:
            model_fields[match.group(1)] = (match.group(2), match.group(3))

    specs = []
    for name in names:
        if name == "id" or name in read_only:
            specs.append(FieldSpec(name, "int", writable=False))
            continue
        field_class, args = model_fields.get(name, ("CharField", ""))
        auto = "auto_now" in args or "auto_now_add" in args
        kind = "datetime" if auto else _kind_for(field_class)
        writable = not auto
        required = (
            writable
            and name not in read_only
            and "blank=True" not in args
            and "null=True" not in args
            and "default=" not in args
        )
        specs.append(FieldSpec(name, kind, required=required, writable=writable))
    return ProjectContract(resource=resource, app=app, api_path=f"api/{resource}", fields=specs)


@dataclass
class Check:
    name: str
    status: str  # passed | failed | skipped
    detail: str = ""


@dataclass
class SmokeResult:
    checks: list = field(default_factory=list)
    ports: list = field(default_factory=list)
    repair_target: str = ""

    def add(self, name, status, detail="", repair_target=""):
        self.checks.append(Check(name, status, detail.strip()))
        if status == "failed" and repair_target and not self.repair_target:
            self.repair_target = repair_target
        return status

    @property
    def ok(self):
        return not any(check.status == "failed" for check in self.checks)

    @property
    def failures(self):
        return [check for check in self.checks if check.status == "failed"]

    @property
    def last_error(self):
        if self.ok:
            return ""
        first = self.failures[0]
        detail = first.detail.splitlines()[0] if first.detail else "failed"
        return f"[smoke] {first.name}: {detail}"

    def status_of(self, name):
        for check in self.checks:
            if check.name == name:
                return check.status
        return None

    def summary(self):
        if any(check.status == "failed" for check in self.checks):
            return "FAILED"
        if not any(check.status == "passed" for check in self.checks):
            return "SKIPPED"
        passed = sum(1 for check in self.checks if check.status == "passed")
        return f"PASSED ({passed} checks)"

    def report(self):
        lines = ["Runtime integration checks:"]
        for check in self.checks:
            suffix = f": {check.detail}" if check.detail else ""
            lines.append(f"  [{check.status}] {check.name}{suffix}")
        lines.append(f"Integration result: {self.summary()}")
        skipped = [check for check in self.checks if check.status == "skipped"]
        if skipped:
            lines.append("Skipped checks: " + "; ".join(f"{c.name} ({c.detail or 'not applicable'})" for c in skipped))
        return "\n".join(lines)


class ManagedServer:
    """One subprocess with a bounded, PID-scoped shutdown."""

    def __init__(self, command, cwd, env=None, name="server"):
        self.command = list(command)
        self.cwd = Path(cwd)
        self.env = env or os.environ.copy()
        self.name = name
        self.process = None
        self.log_path = None

    def start(self):
        handle = tempfile.NamedTemporaryFile(prefix=f"smoke-{self.name}-", suffix=".log", delete=False)
        kwargs = {}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            kwargs["start_new_session"] = True
        self.process = subprocess.Popen(
            self.command,
            cwd=self.cwd,
            env=self.env,
            stdout=handle,
            stderr=subprocess.STDOUT,
            **kwargs,
        )
        self.log_path = handle.name
        handle.close()
        return self

    def poll(self):
        return self.process.poll() if self.process else None

    def log_tail(self, limit=2000):
        if not self.log_path:
            return ""
        try:
            text = Path(self.log_path).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return ""
        return text[-limit:]

    def stop(self):
        """Stop this process tree only; never a pattern-based kill."""
        if not self.process:
            return
        if self.process.poll() is None:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(self.process.pid), "/T", "/F"],
                    capture_output=True,
                )
            else:
                try:
                    os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
                except (ProcessLookupError, PermissionError):
                    pass
                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(os.getpgid(self.process.pid), signal.SIGKILL)
                    except (ProcessLookupError, PermissionError):
                        pass
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        if self.log_path:
            try:
                os.unlink(self.log_path)
            except OSError:
                pass
            self.log_path = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc_info):
        self.stop()
        return False


class SmokeTester:
    BACKEND_STARTUP_TIMEOUT = 60
    FRONTEND_STARTUP_TIMEOUT = 90
    HTTP_TIMEOUT = 10
    MAX_PORT_ATTEMPTS = 3

    def __init__(self, python=None, npm=None):
        self.python = python or sys.executable
        self.npm = npm or shutil.which("npm")
        self._servers = []

    # ------------------------------------------------------------- helpers
    @staticmethod
    def _free_port():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            return sock.getsockname()[1]

    @staticmethod
    def _port_available(port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                return False
            return True

    @staticmethod
    def _request(method, url, payload=None, timeout=None):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            url, data=data, method=method, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout or SmokeTester.HTTP_TIMEOUT) as response:
                body = response.read().decode("utf-8", errors="replace")
                return response.status, body, dict(response.headers)
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode("utf-8", errors="replace"), dict(error.headers)
        except (urllib.error.URLError, OSError) as error:
            return 0, str(error), {}

    @staticmethod
    def _json(body):
        try:
            return json.loads(body)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _items(cls, body):
        data = cls._json(body)
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and isinstance(data.get("results"), list):
            return data["results"]
        return None

    def _wait_until_ready(self, url, timeout, server):
        deadline = time.monotonic() + timeout
        last = "no response"
        while time.monotonic() < deadline:
            exit_code = server.poll()
            if exit_code is not None:
                return False, f"process exited with code {exit_code}" + (
                    f"\n{server.log_tail(800)}" if server.log_tail() else ""
                )
            status, body, _ = self._request("GET", url, timeout=2)
            if status and status < 500:
                return True, ""
            if status:
                return True, ""
            last = body[:200]
            time.sleep(0.3)
        return False, f"timed out after {timeout}s waiting for {url} ({last})\n{server.log_tail(800)}"

    def _stop_all(self):
        for server in reversed(self._servers):
            try:
                server.stop()
            except Exception as error:  # noqa: BLE001 - cleanup must always continue
                print(f"Smoke cleanup warning: {error}")
        self._servers = []

    # -------------------------------------------------------------- backend
    def _start_django(self, root, temp_dir, contract, result, preferred_port=None):
        backend = root / "backend"
        db_path = (temp_dir / "smoke.sqlite3").as_posix()
        (temp_dir / "smoke_settings.py").write_text(
            "from config.settings import *  # noqa: F401,F403\n\n"
            f"DATABASES = {{'default': {{**DATABASES['default'], 'NAME': r'{db_path}'}}}}\n",
            encoding="utf-8",
        )
        env = os.environ.copy()
        env["DJANGO_SETTINGS_MODULE"] = "smoke_settings"
        env["PYTHONPATH"] = os.pathsep.join(
            part for part in [str(temp_dir), str(backend), env.get("PYTHONPATH", "")] if part
        )
        # Keep the generated project free of __pycache__ artifacts.
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        migrate = subprocess.run(
            [self.python, "manage.py", "migrate", "--noinput"],
            cwd=backend,
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if migrate.returncode:
            result.add(
                "backend migrate (isolated db)",
                "failed",
                (migrate.stderr or migrate.stdout or "migrate failed").strip(),
                repair_target=f"backend/apps/{contract.app}/models.py",
            )
            return None
        result.add("backend migrate (isolated db)", "passed", "temporary sqlite database")

        attempts = 1 if preferred_port else self.MAX_PORT_ATTEMPTS
        for attempt in range(1, attempts + 1):
            port = preferred_port if preferred_port else self._free_port()
            server = ManagedServer(
                [
                    self.python,
                    "manage.py",
                    "runserver",
                    f"127.0.0.1:{port}",
                    "--noreload",
                ],
                cwd=backend,
                env=env,
                name="django",
            )
            server.start()
            self._servers.append(server)
            result.ports.append(port)
            ready, reason = self._wait_until_ready(f"http://127.0.0.1:{port}/", self.BACKEND_STARTUP_TIMEOUT, server)
            if ready:
                result.add("backend startup", "passed", f"http://127.0.0.1:{port}")
                return f"http://127.0.0.1:{port}"
            server.stop()
            self._servers.remove(server)
            busy = any(marker in (reason + server.log_tail()).lower() for marker in ADDRESS_IN_USE_MARKERS)
            if busy and attempt < attempts:
                print(f"Smoke: port {port} is busy, retrying with another port.")
                continue
            result.add(
                "backend startup",
                "failed",
                f"port {port}: {reason}",
            )
            return None
        return None

    def _backend_checks(self, base_url, contract, result):
        views = f"backend/apps/{contract.app}/views.py"
        status, body, _ = self._request("GET", base_url + contract.collection_path)
        items = self._items(body)
        if status != 200 or items is None:
            result.add("api list", "failed", f"GET {contract.collection_path} -> {status}: {body[:300]}", repair_target=views)
            return
        result.add("api list", "passed", f"{len(items)} record(s)")

        created_id = None
        status, body, _ = self._request("POST", base_url + contract.collection_path, contract.payload("create"))
        created = self._json(body)
        if status != 201 or not isinstance(created, dict) or "id" not in created:
            result.add("api create", "failed", f"POST {contract.collection_path} -> {status}: {body[:300]}", repair_target=views)
        else:
            missing = [spec.name for spec in contract.fields if spec.name not in created]
            if missing:
                result.add("api create", "failed", f"response is missing fields: {', '.join(missing)}", repair_target=views)
            else:
                created_id = created["id"]
                result.add("api create", "passed", f"id={created_id}, fields={', '.join(spec.name for spec in contract.fields)}")

        if created_id is not None:
            detail = base_url + contract.detail_path(created_id)
            status, body, _ = self._request("GET", detail)
            fetched = self._json(body)
            if status != 200 or not isinstance(fetched, dict) or fetched.get("id") != created_id:
                result.add("api retrieve", "failed", f"GET {contract.detail_path(created_id)} -> {status}: {body[:300]}", repair_target=views)
            else:
                result.add("api retrieve", "passed", f"id={created_id}")

            partial = contract.partial_update()
            if not partial:
                result.add("api partial update", "skipped", "contract has no writable field to change")
            else:
                field_name, value = partial
                status, body, _ = self._request("PATCH", detail, {field_name: value})
                updated = self._json(body)
                if status != 200 or not isinstance(updated, dict) or updated.get(field_name) != value:
                    result.add("api partial update", "failed", f"PATCH {field_name} -> {status}: {body[:300]}", repair_target=views)
                else:
                    result.add("api partial update", "passed", f"{field_name} updated")

            replace_payload = contract.required_payload()
            if partial and partial[0] in replace_payload:
                replace_payload[partial[0]] = partial[1]
            status, body, _ = self._request("PUT", detail, replace_payload)
            replaced = self._json(body)
            if status != 200 or not isinstance(replaced, dict):
                result.add("api replace update", "failed", f"PUT -> {status}: {body[:300]}", repair_target=views)
            else:
                result.add("api replace update", "passed", f"id={replaced.get('id')}")

            status, body, _ = self._request("DELETE", detail)
            if status != 204:
                result.add("api delete", "failed", f"DELETE {contract.detail_path(created_id)} -> {status}: {body[:300]}", repair_target=views)
            else:
                result.add("api delete", "passed", f"id={created_id} deleted")
                status, body, _ = self._request("GET", detail)
                if status != 404:
                    result.add("api delete verification", "failed", f"GET after delete -> {status}: {body[:200]}", repair_target=views)
                else:
                    result.add("api delete verification", "passed", "deleted record returns 404")

        if contract.required_fields:
            status, body, _ = self._request("POST", base_url + contract.collection_path, {})
            if status != 400:
                result.add("api invalid input", "failed", f"POST {{}} -> {status} (expected 400): {body[:300]}", repair_target=views)
            else:
                result.add("api invalid input", "passed", "missing required fields rejected with 400")
        else:
            result.add("api invalid input", "skipped", "contract has no required field to omit")

        missing = base_url + contract.detail_path(999999)
        status, body, _ = self._request("GET", missing)
        if status != 404:
            result.add("api missing resource", "failed", f"GET 999999 -> {status} (expected 404): {body[:200]}", repair_target=views)
        else:
            result.add("api missing resource", "passed", "unknown id returns 404")

    # ------------------------------------------------------------- frontend
    @staticmethod
    def _proxy_target(vite_config):
        """(port, overridable) declared by the generated Vite proxy, if any."""
        text = _read(vite_config)
        if "/api" not in text:
            return None, False
        overridable = "VITE_API_PROXY_TARGET" in text
        match = re.search(r"http://127\.0\.0\.1:(\d+)", text)
        return (int(match.group(1)) if match else None), overridable

    def _start_vite(self, root, result, api_target_port=None):
        frontend = root / "frontend"
        if not self.npm:
            result.add("frontend startup", "skipped", "npm is not available")
            return None
        if not (frontend / "node_modules").exists():
            result.add("frontend startup", "skipped", "frontend dependencies are not installed")
            return None
        env = os.environ.copy()
        if api_target_port:
            env["VITE_API_PROXY_TARGET"] = f"http://127.0.0.1:{api_target_port}"
        for attempt in range(1, self.MAX_PORT_ATTEMPTS + 1):
            port = self._free_port()
            server = ManagedServer(
                [self.npm, "run", "dev", "--", "--host", "127.0.0.1", "--port", str(port), "--strictPort"],
                cwd=frontend,
                env=env,
                name="vite",
            )
            server.start()
            self._servers.append(server)
            result.ports.append(port)
            ready, reason = self._wait_until_ready(f"http://127.0.0.1:{port}/", self.FRONTEND_STARTUP_TIMEOUT, server)
            if ready:
                result.add("frontend startup", "passed", f"http://127.0.0.1:{port}")
                return f"http://127.0.0.1:{port}"
            server.stop()
            self._servers.remove(server)
            busy = any(marker in (reason + server.log_tail()).lower() for marker in ADDRESS_IN_USE_MARKERS)
            if busy and attempt < self.MAX_PORT_ATTEMPTS:
                continue
            result.add("frontend startup", "failed", f"port {port}: {reason}")
            return None
        return None

    def _frontend_checks(self, base_url, contract, backend_port, result, project_root):
        status, body, _ = self._request("GET", base_url + "/")
        if status != 200 or 'id="root"' not in body:
            result.add("frontend page", "failed", f"GET / -> {status}")
        else:
            result.add("frontend page", "passed", "index.html served")

        if not contract:
            result.add("api proxy", "skipped", "project has no backend")
            return

        port, overridable = self._proxy_target(Path(project_root) / "frontend" / "vite.config.js")
        if not overridable and port and port != backend_port:
            result.add(
                "api proxy",
                "skipped",
                f"vite proxy is fixed to 127.0.0.1:{port} and the backend smoke server runs on {backend_port}",
            )
            return

        status, body, _ = self._request("GET", base_url + contract.collection_path)
        items = self._items(body)
        if status != 200 or items is None:
            result.add("api proxy list", "failed", f"GET {contract.collection_path} via vite -> {status}: {body[:300]}", repair_target="frontend/vite.config.js")
            return
        result.add("api proxy list", "passed", f"{len(items)} record(s) through the dev proxy")

        status, body, _ = self._request("POST", base_url + contract.collection_path, contract.payload("proxy"))
        created = self._json(body)
        if status != 201 or not isinstance(created, dict) or "id" not in created:
            result.add("api proxy create", "failed", f"POST via vite -> {status}: {body[:300]}", repair_target="frontend/vite.config.js")
            return
        result.add("api proxy create", "passed", f"id={created['id']}")

        status, body, _ = self._request("DELETE", base_url + contract.detail_path(created["id"]))
        if status != 204:
            result.add("api proxy delete", "failed", f"DELETE via vite -> {status}: {body[:200]}", repair_target="frontend/vite.config.js")
        else:
            result.add("api proxy delete", "passed", f"id={created['id']} deleted")

    # ------------------------------------------------------------------ run
    def run(self, project_root, plan):
        root = Path(project_root)
        result = SmokeResult()
        project_type = plan.get("project_type")
        has_backend = project_type in {"api_only", "full_stack"} and (root / "backend").exists()
        has_frontend = project_type in {"frontend_only", "full_stack"} and (root / "frontend").exists()

        if not has_backend:
            result.add("backend runtime", "skipped", "project has no backend")
        if not has_frontend:
            result.add("frontend runtime", "skipped", "project has no frontend")
        if not has_backend and not has_frontend:
            result.add("integration", "skipped", "nothing to integrate")
            return result

        contract = None
        if has_backend:
            try:
                contract = load_contract(root)
            except ContractError as error:
                result.add("api contract", "failed", str(error))
                return result

        temp_dir = Path(tempfile.mkdtemp(prefix="ai-developer-smoke-"))
        try:
            backend_url = None
            if has_backend:
                preferred_port = None
                if has_frontend:
                    proxy_port, overridable = self._proxy_target(root / "frontend" / "vite.config.js")
                    if proxy_port and not overridable and self._port_available(proxy_port):
                        preferred_port = proxy_port
                backend_url = self._start_django(root, temp_dir, contract, result, preferred_port)
                if backend_url:
                    self._backend_checks(backend_url, contract, result)
            if has_frontend:
                backend_port = int(backend_url.rsplit(":", 1)[1]) if backend_url else None
                frontend_url = self._start_vite(root, result, api_target_port=backend_port)
                if frontend_url:
                    self._frontend_checks(frontend_url, contract, backend_port, result, root)
        finally:
            self._stop_all()
            shutil.rmtree(temp_dir, ignore_errors=True)
        return result
