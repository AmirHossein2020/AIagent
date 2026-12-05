"""B2.3.4 acceptance: generate, run, migrate, test and exercise the application.

This is the test the phase is judged by. It builds a project from the sealed
fixture into a temporary directory, then treats the output as a real project:

1. Django system checks;
2. ``makemigrations --check --dry-run`` (the committed migrations must be current);
3. ``migrate`` against a temporary SQLite database;
4. the generated suite (16 tests: persistence, session auth, CSRF, tenant
   isolation, ownership, workflow, unapproved operations);
5. a live ``runserver`` session flow over HTTP: login, CSRF, create, list,
   owner update, staff transition, illegal transition, cross-tenant refusal,
   and a cross-tenant relation assignment that the backend rejects;
6. the frontend build, when Node is available and ``B234_FRONTEND=1``.

Nothing here touches a production system, a real website or an existing output
directory.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from b234_fixtures import sealed_audit
from fullstack import contract as C
from fullstack.generation import generate, openapi
from fullstack.generation.assemble import env_example, readme
from fullstack.generation.input import prepare

PYTHON = sys.executable
PORT = 8791
BASE = f"http://127.0.0.1:{PORT}"
FRONTEND = os.environ.get("B234_FRONTEND") == "1"
NPM = shutil.which("npm")


def _env(root, db):
    environment = dict(os.environ)
    environment.update(
        {
            "PYTHONIOENCODING": "utf-8",
            "DJANGO_SECRET_KEY": "b234-acceptance-key",
            "DJANGO_DEBUG": "0",
            "DJANGO_DB_PATH": str(db),
            "DJANGO_ALLOWED_HOSTS": "127.0.0.1,localhost,testserver",
            "PYTHONPATH": str(Path(root) / "backend"),
        }
    )
    return environment


def _run(command, cwd, env, timeout=240):
    return subprocess.run(
        command,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


class GenerationAcceptanceTests(unittest.TestCase):
    """One generated project, exercised by every required surface."""

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="b234-accept-")
        cls.root = Path(cls.temporary.name)
        cls.audit = sealed_audit(cls.root / "audit")
        cls.project = cls.root / "Order Desk"
        cls.result = generate(cls.audit, cls.project)
        cls.backend = cls.project / "backend"
        cls.db = cls.root / "acceptance.sqlite3"
        cls.env = _env(cls.project, cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_generation_published_a_project(self):
        self.assertTrue(self.result.ok, self.result.to_dict())
        self.assertEqual(self.result.details["attempts"], 1)
        for relative in (
            "backend/manage.py",
            "backend/requirements.txt",
            "frontend/package.json",
            "frontend/src/api/client.ts",
            "openapi/openapi.json",
            "README.md",
            ".env.example",
        ):
            self.assertTrue((self.project / relative).exists(), relative)
        self.assertEqual(
            self.result.details["payload_sha256"],
            C.payload_hash(C.read_contract(self.audit)),
        )

    def test_migrations_are_present_and_current(self):
        migrations = sorted(self.backend.glob("apps/*/migrations/0001_initial.py"))
        self.assertEqual(len(migrations), 3, migrations)
        pending = _run([PYTHON, "manage.py", "makemigrations", "--check", "--dry-run"], self.backend, self.env)
        self.assertEqual(pending.returncode, 0, pending.stdout + pending.stderr)

    def test_system_check_and_migrate(self):
        check = _run([PYTHON, "manage.py", "check"], self.backend, self.env)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        migrate = _run([PYTHON, "manage.py", "migrate", "--noinput"], self.backend, self.env)
        self.assertEqual(migrate.returncode, 0, migrate.stdout + migrate.stderr)

    def test_the_generated_suite_passes(self):
        completed = _run([PYTHON, "manage.py", "test", "--verbosity", "1"], self.backend, self.env, timeout=300)
        self.assertEqual(completed.returncode, 0, completed.stdout[-6000:] + completed.stderr[-3000:])
        self.assertIn("OK", completed.stderr + completed.stdout)

    def test_openapi_describes_exactly_the_generated_api(self):
        document = json.loads((self.project / "openapi/openapi.json").read_text(encoding="utf-8"))
        prepared = prepare(self.audit)
        self.assertTrue(prepared.ok)
        self.assertEqual(openapi.validate_document(document, prepared.input), ())
        self.assertIn("/api/order/{pk}/transitions/ship/", document["paths"])
        self.assertNotIn("delete", document["paths"].get("/api/order/{pk}/", {}))

    @unittest.skipUnless(NPM, "npm is required for the frontend build")
    @unittest.skipUnless(FRONTEND, "set B234_FRONTEND=1 to run the frontend build")
    def test_the_frontend_builds(self):
        frontend = self.project / "frontend"
        install = _run([NPM, "install", "--no-audit", "--no-fund"], frontend, dict(os.environ), timeout=300)
        self.assertEqual(install.returncode, 0, install.stdout[-3000:] + install.stderr[-3000:])
        build = _run([NPM, "run", "build"], frontend, dict(os.environ), timeout=300)
        self.assertEqual(build.returncode, 0, build.stdout[-4000:] + build.stderr[-3000:])
        self.assertTrue((frontend / "dist/index.html").exists())

    def test_a_live_session_flow_reaches_the_backend(self):
        self._prepare_database()
        process = subprocess.Popen(
            [PYTHON, "manage.py", "runserver", f"127.0.0.1:{PORT}", "--noreload"],
            cwd=str(self.backend),
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        try:
            self._wait(timeout=40)
            self._flow()
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()

    # ------------------------------------------------------------------ helpers
    def _prepare_database(self):
        migrate = _run([PYTHON, "manage.py", "migrate", "--noinput"], self.backend, self.env)
        self.assertEqual(migrate.returncode, 0, migrate.stdout + migrate.stderr)
        self._seed_users()

    def _wait(self, timeout):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                urllib.request.urlopen(BASE + "/api/auth/session/", timeout=2)
                return
            except urllib.error.HTTPError:
                return
            except Exception:
                time.sleep(0.4)
        self.fail("the generated server did not answer")

    class Session:
        def __init__(self, jar):
            import http.cookiejar

            self.jar = jar
            self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

        def cookie(self, name):
            for item in self.jar:
                if item.name == name:
                    return item.value
            return ""

        def call(self, method, path, body=None, csrf=True):
            data = json.dumps(body).encode() if body is not None else None
            request = urllib.request.Request(BASE + path, data=data, method=method)
            if body is not None:
                request.add_header("Content-Type", "application/json")
            if csrf:
                token = self.cookie("csrftoken")
                if not token:
                    self.opener.open(urllib.request.Request(BASE + "/api/auth/csrf/"))
                    token = self.cookie("csrftoken")
                request.add_header("X-CSRFToken", token)
            try:
                response = self.opener.open(request)
                raw = response.read().decode()
                return response.status, json.loads(raw) if raw else None
            except urllib.error.HTTPError as error:
                raw = error.read().decode()
                return error.code, json.loads(raw) if raw else None

        def login(self, username, password="pw-b234-strong"):
            status, payload = self.call("POST", "/api/auth/login/", {"username": username, "password": password})
            self.last = (status, payload)
            return status, payload

    def _session(self):
        import http.cookiejar

        return self.Session(http.cookiejar.CookieJar())

    def _flow(self):
        self._seed_users()
        anonymous = self._session()
        status, _ = anonymous.call("GET", "/api/order/", csrf=False)
        self.assertEqual(status, 403)

        owner = self._session()
        status, session = owner.login("owner")
        self.assertEqual(status, 200, session)
        self.assertTrue(session["authenticated"])

        status, customer = owner.call("POST", "/api/customer/", {"name": "Acme"})
        self.assertEqual(status, 201, customer)
        self.assertEqual(customer["tenant"], 101)

        status, order = owner.call(
            "POST", "/api/order/", {"name": "Order 1", "quantity": 2, "customer_id": customer["id"]}
        )
        self.assertEqual(status, 201, order)
        self.assertEqual(order["status"], "new")

        status, listing = owner.call("GET", "/api/order/")
        self.assertEqual(status, 200)
        self.assertEqual(listing["count"], 1)

        status, updated = owner.call("PATCH", f"/api/order/{order['id']}/", {"name": "Order 1b"})
        self.assertEqual((status, updated["name"]), (200, "Order 1b"))

        status, _ = owner.call("PATCH", f"/api/order/{order['id']}/", {"owner": 9999})
        self.assertEqual(status, 200)
        status, reread = owner.call("GET", f"/api/order/{order['id']}/")
        self.assertEqual(reread["owner"], session["user"]["id"], "owner must not be client-assignable")

        status, _ = owner.call("POST", f"/api/order/{order['id']}/transitions/ship/")
        self.assertEqual(status, 403)

        manager = self._session()
        status, _ = manager.login("manager")
        self.assertEqual(status, 200)
        status, shipped = manager.call("POST", f"/api/order/{order['id']}/transitions/ship/")
        self.assertEqual((status, shipped["status"]), (200, "shipped"))
        status, again = manager.call("POST", f"/api/order/{order['id']}/transitions/ship/")
        self.assertEqual(status, 409)
        self.assertEqual(again["error"]["code"], "invalid_transition")

        other = self._session()
        status, _ = other.login("other")
        self.assertEqual(status, 200)
        status, _ = other.call("GET", f"/api/order/{order['id']}/")
        self.assertEqual(status, 404)
        status, foreign = other.call("POST", "/api/customer/", {"name": "Other Co", "tenant": 999})
        self.assertEqual((status, foreign["tenant"]), (201, 202))

        # A relation may not point across the tenant boundary.
        status, rejected = other.call(
            "POST", "/api/order/", {"name": "Cross", "quantity": 1, "customer_id": customer["id"]}
        )
        self.assertEqual(status, 400, rejected)

    def _seed_users(self):
        code = (
            "from apps.accounts.models import User\n"
            "for username, tenant, staff in (('owner', 101, False), ('other', 202, False), ('manager', 101, True)):\n"
            "    user, created = User.objects.get_or_create(username=username, defaults={'tenant_id': tenant, 'is_staff': staff})\n"
            "    user.tenant_id = tenant\n"
            "    user.is_staff = staff\n"
            "    user.set_password('pw-b234-strong')\n"
            "    user.save()\n"
        )
        completed = _run([PYTHON, "manage.py", "shell", "-c", code], self.backend, self.env)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)



if __name__ == "__main__":
    unittest.main()
