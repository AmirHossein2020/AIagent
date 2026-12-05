"""Verify one generated B2.4 application: Django, migrations, its own suite, HTTP.

    python b24_verify_app.py commerce

The checks are deliberately hostile. Each probe records the HTTP status it saw and
a verdict, so the report can say what passed, what failed and what the product does
not implement, instead of inferring behaviour from generated source.
"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import b24_scenarios as S  # noqa: E402

PYTHON = str(ROOT / "venv" / "Scripts" / "python.exe")
NPM = shutil.which("npm") or r"C:\Program Files\nodejs\npm.CMD"
PASSWORD = "pw-b24-strong"
PORTS = {"commerce": 8811, "booking": 8812, "admin": 8813, "social": 8814}


def _run(command, cwd, env, timeout=300):
    return subprocess.run(
        command, cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


def _environment(project, database):
    environment = dict(os.environ)
    environment.update(
        {
            "PYTHONIOENCODING": "utf-8",
            "DJANGO_SECRET_KEY": "b24-verification-key",
            "DJANGO_DEBUG": "0",
            "DJANGO_DB_PATH": str(database),
            "DJANGO_ALLOWED_HOSTS": "127.0.0.1,localhost,testserver",
            "PYTHONPATH": str(Path(project) / "backend"),
        }
    )
    return environment


def _seed(project, env, scenario):
    tenant = scenario["ownership"]["kind"] in ("tenant", "tenant_owner")
    rows = "('owner', 1), ('other', 2), ('carol', 3)"
    for username, identifier in (("owner", 1), ("other", 2), ("carol", 3)):
        staff = username != "carol"
        tenant_value = "101" if username in ("owner", "carol") else "202"
        defaults = "{'is_staff': %s}" % ("True" if staff else "False")
        if tenant:
            defaults = "{'is_staff': %s, 'tenant_id': %s}" % ("True" if staff else "False", tenant_value)
        code = (
            "from apps.accounts.models import User\n"
            f"user, _ = User.objects.get_or_create(username='{username}', defaults={defaults})\n"
            f"user.is_staff = {staff}\n"
            "user.set_password('%s')\n" % PASSWORD
            + ("user.tenant_id = %s\n" % tenant_value if tenant else "")
            + "user.save()\n"
        )
        completed = _run([PYTHON, "manage.py", "shell", "-c", code], Path(project) / "backend", env)
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr[-2000:])
    return tenant


class Session:
    def __init__(self, base):
        self.base = base
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        self.cookie = ""

    def csrf(self):
        self.opener.open(urllib.request.Request(self.base + "/api/auth/csrf/"))
        for item in self.opener.handlers:
            if hasattr(item, "cookiejar"):
                for cookie in item.cookiejar:
                    if cookie.name == "csrftoken":
                        return cookie.value
        return ""

    def call(self, method, path, body=None, csrf=True):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method)
        if body is not None:
            request.add_header("Content-Type", "application/json")
        if csrf:
            token = self.csrf()
            request.add_header("X-CSRFToken", token)
        try:
            response = self.opener.open(request, timeout=20)
            status, raw = response.status, response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            status, raw = error.code, error.read().decode("utf-8")
        except (TimeoutError, OSError) as error:
            # A hung endpoint is a finding of its own, not a reason to lose the
            # whole report. Record it and keep probing.
            return "timeout", {"error": type(error).__name__}
        try:
            payload = json.loads(raw) if raw else None
        except ValueError:
            payload = raw[:200]
        return status, payload

    def login(self, username):
        return self.call("POST", "/api/auth/login/", {"username": username, "password": PASSWORD})


def _wait(url, timeout=40):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except urllib.error.HTTPError:
            return True
        except Exception:  # noqa: BLE001 - readiness poll
            time.sleep(0.4)
    return False


def verify(name):
    scenario = S.SCENARIOS[name]
    project = ROOT / "output" / "b24" / ("B24 {} {}".format(scenario["title"], scenario["label"]))
    backend = project / "backend"
    root = Path(tempfile.mkdtemp(prefix="b24-verify-"))
    database = root / "app.sqlite3"
    env = _environment(project, database)
    report = {"scenario": name, "project": str(project), "checks": {}, "probes": {}}

    def record(key, ok, detail):
        report["checks"][key] = {"ok": bool(ok), "detail": str(detail)[-1500:]}

    check = _run([PYTHON, "manage.py", "check"], backend, env)
    record("django_check", check.returncode == 0, check.stdout + check.stderr)
    pending = _run([PYTHON, "manage.py", "makemigrations", "--check", "--dry-run"], backend, env)
    record("migrations_consistent", pending.returncode == 0, pending.stdout + pending.stderr)
    migrate = _run([PYTHON, "manage.py", "migrate", "--noinput"], backend, env)
    record("migrate", migrate.returncode == 0, migrate.stdout + migrate.stderr)

    tenant = _seed(project, env, scenario)
    report["tenant_scoped"] = tenant

    suite = _run([PYTHON, "manage.py", "test", "--verbosity", "1"], backend, env, timeout=600)
    record("generated_suite", suite.returncode == 0, suite.stdout[-2500:] + suite.stderr[-1500:])

    port = PORTS[name]
    base = "http://127.0.0.1:{}".format(port)
    server = subprocess.Popen(
        [PYTHON, "manage.py", "runserver", "127.0.0.1:{}".format(port), "--noreload"],
        cwd=str(backend), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        if not _wait(base + "/api/auth/csrf/"):
            raise RuntimeError("the generated server never became ready")
        report["probes"] = _probes(name, scenario, base)
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()

    report["database_rows"] = _row_count(database)
    report["root"] = str(root)
    return report


def _row_count(database):
    if not Path(database).exists():
        return {}
    connection = sqlite3.connect(database)
    try:
        tables = [
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        ]
        counts = {}
        for table in tables:
            try:
                counts[table] = connection.execute("SELECT COUNT(*) FROM {}".format(table)).fetchone()[0]
            except sqlite3.Error:
                continue
        return counts
    finally:
        connection.close()


def _probes(name, scenario, base):
    resource = scenario["resource"]
    # The generated router mounts the resource at its singular api_path
    # (apps/order/urls.py: path("order/", ...)), not at the fixture's plural.
    listing = "/api/{}/".format(scenario["resource"])
    probes = {}

    anonymous = Session(base)
    probes["anonymous_list"] = anonymous.call("GET", listing, csrf=False)[0]
    probes["anonymous_create"] = anonymous.call("POST", listing, {scenario["fields"][0]["name"]: "x"}, csrf=False)[0]

    owner = Session(base)
    probes["owner_login"] = owner.login("owner")[0]
    probes["wrong_password"] = Session(base).call(
        "POST", "/api/auth/login/", {"username": "owner", "password": "wrong"}
    )[0]

    payload = {scenario["fields"][0]["name"]: "First {}".format(scenario["label"])}
    if len(scenario["fields"]) > 1:
        second = scenario["fields"][1]
        payload[second["name"]] = (
            2
            if second["type"] in ("int", "number")
            else ("2026-12-20" if second["type"] == "date" else "details")
        )
    poisoned = dict(payload)
    poisoned.update({"owner": 9999, "tenant": 9999, "status": "forged", "unknown": "x"})
    status, created = owner.call("POST", listing, poisoned)
    probes["mass_assignment_create"] = {
        "status": status,
        "stored_owner": (created or {}).get("owner") if isinstance(created, dict) else None,
        "stored_tenant": (created or {}).get("tenant") if isinstance(created, dict) else None,
        "stored_status": (created or {}).get("status") if isinstance(created, dict) else None,
    }
    identifier = (created or {}).get("id") if isinstance(created, dict) else None

    probes["csrf_absent_create"] = owner.call("POST", listing, {"title": "no token"}, csrf=False)[0]
    probes["missing_required"] = owner.call("POST", listing, {})[0]
    probes["negative_quantity"] = (
        owner.call("POST", listing, {"quantity": -5, scenario["fields"][0]["name"]: "negative"})[0]
        if any(field["name"] == "quantity" for field in scenario["fields"])
        else "not-applicable"
    )

    if identifier is not None:
        detail = "{}{}/".format(listing, identifier)
        probes["detail_read"] = owner.call("GET", detail)[0]
        other = Session(base)
        probes["other_login"] = other.login("other")[0]
        probes["cross_tenant_read"] = other.call("GET", detail)[0]
        probes["cross_tenant_update"] = other.call(
            "PATCH", detail, {scenario["fields"][0]["name"]: "hijacked"}
        )[0]
        probes["owner_update"] = owner.call(
            "PATCH", detail, {scenario["fields"][0]["name"]: "Updated {}".format(scenario["label"])}
        )[0]
        probes["sql_injection"] = owner.call(
            "PATCH", detail, {scenario["fields"][0]["name"]: "' OR 1=1 --"}
        )[0]
        status, reread = owner.call("GET", detail)
        probes["sql_injection_stored_literally"] = (
            isinstance(reread, dict) and reread.get(scenario["fields"][0]["name"]) == "' OR 1=1 --"
        )
        probes["delete_not_declared"] = owner.call("DELETE", detail)[0]

    if "transition" in scenario["operations"]:
        transition = scenario["transitions"][0]
        path = "{}{}/transitions/{}/".format(listing, identifier, transition["name"])
        probes["transition"] = owner.call("POST", path, {})[0]
        probes["invalid_transition"] = owner.call("POST", path, {})[0]
        if transition["actor"] == "staff" and "transition" in scenario["operations"]:
            carol = Session(base)
            carol.login("carol")
            probes["non_staff_transition"] = carol.call("POST", path, {})[0]

    if name == "admin":
        carol = Session(base)
        carol.login("carol")
        probes["non_staff_list"] = carol.call("GET", listing)[0]
        probes["non_staff_create"] = carol.call("POST", listing, {"name": "Intruder"})[0]

    if name == "social":
        public = Session(base)
        probes["public_feed"] = public.call("GET", listing, csrf=False)[0]
        anonymous_create = public.call("POST", listing, {"title": "anon"}, csrf=False)[0]
        probes["public_create_refused"] = anonymous_create

    # Duplicate submission: the product declares no idempotency, so this must be
    # recorded as an observed limitation rather than assumed protected.
    duplicate = dict(payload)
    probes["duplicate_create_statuses"] = [
        owner.call("POST", listing, duplicate)[0],
        owner.call("POST", listing, duplicate)[0],
    ]
    return probes


if __name__ == "__main__":
    result = verify(sys.argv[1])
    out = ROOT / "b24_audit" / ("verify_" + sys.argv[1] + ".json")
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2)[:6000])
