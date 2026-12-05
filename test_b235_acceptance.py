"""B2.3.5 acceptance: the three architectures, end to end.

1. **Static/content** — the recorded python.org plan goes through the existing
   static pipeline and publishes a frontend-only project (no backend).
2. **Catalogue** — the recorded books.toscrape.com plan (a commerce reference) is
   reported ``blocked.needs_user_input`` with its catalogue capabilities named and
   no checkout invented; a catalogue-only plan publishes a frontend that lists the
   catalogue and still has no backend, order or payment surface.
3. **Functional** — a controlled local application with sessions, two tenants,
   persistent rows and a guarded transition is exercised over real HTTP; its
   confirmed observations and owner facts become a contract, a test owner approves
   it through the real approval API, and the generator builds and publishes an
   independent application that is then run and attacked over HTTP.

The static runs never install or build unless ``B235_FRONTEND=1``; the generated
frontend build is gated behind the same flag.
"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import b235_fixtures as F
from b235_fixture_site import ControlledPostSite
from core.website_request import parse_website_request
from fullstack import contract as C
from fullstack import intake
from fullstack.from_url import url_to_application
from fullstack.generation import openapi
from fullstack.generation.input import prepare
from site_pipeline import ReconstructionConfig, reconstruct_website
from site_pipeline.pipeline import STAGING_DIRNAME
from site_spec import build_spec
from site_spec_tests import fixtures as spec_fixtures
from website_plan import adapt, validate_plan

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable
PORT = 8792
BASE = f"http://127.0.0.1:{PORT}"
BUILD = os.environ.get("B235_FRONTEND") == "1"
NPM = shutil.which("npm")
PLANS = {
    "python": ROOT / "f22_audit" / "python.org" / "plan" / "website_plan.json",
    "books": ROOT / "f23_audit" / "books.toscrape.com" / "plan" / "website_plan.json",
}


def _run(command, cwd, env, timeout=300):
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


def _env(root, db):
    environment = dict(os.environ)
    environment.update(
        {
            "PYTHONIOENCODING": "utf-8",
            "DJANGO_SECRET_KEY": "b235-acceptance-key",
            "DJANGO_DEBUG": "0",
            "DJANGO_DB_PATH": str(db),
            "DJANGO_ALLOWED_HOSTS": "127.0.0.1,localhost,testserver",
            "PYTHONPATH": str(Path(root) / "backend"),
        }
    )
    return environment


class StaticAndCatalogueTests(unittest.TestCase):
    """Scenarios 1 and 2: the architecture decides, and nothing is invented."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="b235-static-")
        self.root = Path(self.temporary.name)
        self.output = self.root / "output"

    def tearDown(self):
        self.temporary.cleanup()

    def run_plan(self, plan_path, slug):
        request = parse_website_request("https://example.test/")
        return reconstruct_website(
            request,
            config=ReconstructionConfig(
                output_dir=self.root / "audit" / slug,
                plan_path=Path(plan_path),
                output_root=str(self.output),
                build=BUILD,
                verify=False,
            ),
            log=lambda message: None,
        )

    def test_python_org_publishes_a_frontend_only_application(self):
        result = self.run_plan(PLANS["python"], "python")
        self.assertEqual(result.status, "ok", result.message)
        project = Path(result.project_path)
        self.assertTrue((project / "frontend" / "index.html").is_file())
        self.assertFalse((project / "backend").exists(), "a static site grew a backend")
        self.assertFalse((self.output / STAGING_DIRNAME).exists() and any((self.output / STAGING_DIRNAME).iterdir()))
        # The URL-to-contract path agrees and drafts nothing for it.
        drafted = intake.draft(plan_path=PLANS["python"], audit_dir=self.root / "intake")
        self.assertFalse(drafted.ok)
        self.assertEqual(drafted.result.code, "refused.route_architecture_mismatch")
        self.assertIsNone(C.read_contract(self.root / "intake"))

    def test_books_toscrape_stops_without_inventing_a_checkout(self):
        drafted = intake.draft(plan_path=PLANS["books"], audit_dir=self.root / "intake")
        self.assertFalse(drafted.ok)
        self.assertEqual(drafted.result.code, "blocked.needs_user_input")
        capabilities = drafted.result.details["capabilities"]
        self.assertIn("cap.catalog_routes", capabilities)
        self.assertIn("cap.add_to_cart", capabilities)
        self.assertIsNone(C.read_contract(self.root / "intake"))
        # The existing static pipeline refuses the same plan, and publishes nothing.
        result = self.run_plan(PLANS["books"], "books")
        self.assertEqual(result.status, "blocked", result.message)
        self.assertFalse(self.output.exists() and any(self.output.iterdir()))

    def test_a_catalogue_plan_publishes_listings_without_a_backend(self):
        plan = adapt(build_spec(spec_fixtures.product_cards_site()))
        self.assertTrue(validate_plan(plan).ok)
        path = self.root / "catalogue_plan.json"
        path.write_text(json.dumps(plan), encoding="utf-8")
        result = self.run_plan(path, "catalogue")
        self.assertEqual(result.status, "ok", result.message)
        project = Path(result.project_path)
        self.assertFalse((project / "backend").exists(), "a catalogue is not a transactional application")
        html = " ".join(
            item.read_text(encoding="utf-8", errors="replace")
            for item in project.rglob("*.html")
            if "node_modules" not in item.parts
        ).lower()
        self.assertNotIn("checkout", html)
        self.assertNotIn("payment", html)
        self.assertNotIn("/orders", html)


class FunctionalApplicationTests(unittest.TestCase):
    """Scenario 3: a controlled application, observed for real, then regenerated."""

    @classmethod
    def setUpClass(cls):
        # A killed runserver on Windows can hold its SQLite file for a moment;
        # leaked temp files must not fail a suite whose assertions passed.
        cls.temporary = tempfile.TemporaryDirectory(prefix="b235-functional-", ignore_cleanup_errors=True)
        cls.root = Path(cls.temporary.name)
        cls.site = ControlledPostSite(cls.root / "fixture").migrate().start()
        cls.plan_path = F.plan_file(cls.root)
        cls.observations, cls.notes = cls._exercise()
        cls.audit = cls.root / "audit"
        cls.project = cls.root / "Signal Desk"
        cls.blocked_target = cls.root / "blocked-project"
        cls.project_result = url_to_application(
            plan_path=cls.plan_path,
            audit_dir=cls.audit,
            target=cls.blocked_target,
            facts=F.facts(),
            observations=cls.observations,
        )
        cls.approved_result = None
        if cls.project_result.code == "blocked.missing_approved_schema":
            contract = C.read_contract(cls.audit)
            from fullstack import operations as O

            evidence = O.read_evidence(cls.audit)
            cls.approved_result = url_to_application(
                plan_path=cls.plan_path,
                audit_dir=cls.audit,
                target=cls.project,
                facts=F.facts(),
                observations=cls.observations,
                owner_approvals=F.approvals_for(contract, evidence),
            )
        cls.backend = cls.project / "backend"
        cls.db = cls.root / "application.sqlite3"
        cls.env = _env(cls.project, cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.site.stop()
        cls.temporary.cleanup()

    # ------------------------------------------------------------ real fixture
    @classmethod
    def _http(cls, method, path, body=None, cookie=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(cls.site.base_url + path, data=data, method=method)
        if body is not None:
            request.add_header("Content-Type", "application/json")
        if cookie:
            request.add_header("Cookie", cookie)
        try:
            response = urllib.request.urlopen(request, timeout=5)
            raw = response.read().decode()
            return response.status, json.loads(raw) if raw else None, response.headers.get("Set-Cookie")
        except urllib.error.HTTPError as error:
            raw = error.read().decode()
            return error.code, json.loads(raw) if raw else None, None

    @classmethod
    def _login(cls, username, password):
        status, payload, cookie = cls._http("POST", "/api/login/", {"username": username, "password": password})
        assert status == 200, (status, payload)
        return cookie.split(";")[0]

    @classmethod
    def _observation(cls, verb, status, effect, *, cookie, method, path, auth, workflow=None, fields=None):
        return {
            "operation_id": f"post.{verb}",
            "workflow": workflow,
            "observation": {
                "mode": "sandbox",
                "origin": cls.site.base_url,
                "started_at": "2026-11-30T12:00:00+00:00",
                "request": {"method": method, "path": path, "fields": fields or []},
                "response": {"status": status, "location": "", "excerpt": ""},
                "expected_effects": [effect] if effect else [],
                "observed_effects": (
                    [{"kind": effect, "path": path, "identifier": "1", "detail": "controlled fixture"}]
                    if effect
                    else []
                ),
                "auth_required": auth,
                "confidence": 0.95,
                "validation": {"status": status, "errors": []},
                "idempotency": {"tested": False, "second_effect": "unknown"},
                "reversal": {"performed": False, "result": "not_applicable"},
                "limitations": [],
            },
        }

    @classmethod
    def _exercise(cls):
        """Exercise the controlled application over HTTP and record what happened."""
        notes = {}
        alice = cls._login("alice", "alice-pw")
        bob = cls._login("bob", "bob-pw")

        status, listing, _ = cls._http("GET", "/api/posts/", cookie=alice)
        notes["list_status"] = status
        read = cls._observation(
            "read", status, "", cookie=alice, method="GET", path="/api/posts/", auth="required"
        )

        status, created, _ = cls._http("POST", "/api/posts/", {"title": "Ship the notes", "body": "hello"}, cookie=alice)
        assert status == 201, (status, created)
        notes["created"] = created
        create = cls._observation(
            "create", status, "create_record", cookie=alice,
            method="POST", path="/api/posts/", auth="required", fields=["title", "body"],
        )

        status, updated, _ = cls._http(
            "PATCH", f"/api/posts/{created['id']}/", {"title": "Ship the release notes"}, cookie=alice
        )
        notes["update_status"] = status
        update = cls._observation(
            "update", status, "update_status", cookie=alice,
            method="PATCH", path=f"/api/posts/{created['id']}/", auth="required", fields=["title"],
        )

        status, published, _ = cls._http("POST", f"/api/posts/{created['id']}/publish", {}, cookie=alice)
        notes["publish_status"] = status
        transition = cls._observation(
            "transition", status, "update_status", cookie=alice,
            method="POST", path=f"/api/posts/{created['id']}/publish", auth="staff",
            workflow={"workflow_id": "wf.publish", "transition": "publish", "from": "draft", "to": "published"},
        )

        # Negative checks on the *fixture*, so the observations mean something.
        status, _ignored, _ = cls._http("POST", "/api/posts/", {"title": "anonymous"}, None)
        notes["anonymous_create"] = status
        status, _ignored, _ = cls._http("GET", f"/api/posts/{created['id']}/", cookie=bob)
        notes["cross_tenant_read"] = status
        status, _ignored, _ = cls._http("POST", f"/api/posts/{created['id']}/publish", {}, cookie=alice)
        notes["repeat_transition"] = status
        return [read, create, update, transition], notes

    # --------------------------------------------------------------- contract
    def test_the_fixture_was_a_real_application(self):
        self.assertEqual(self.notes["list_status"], 200)
        self.assertEqual(self.notes["update_status"], 200)
        self.assertEqual(self.notes["publish_status"], 200)
        self.assertEqual(self.notes["anonymous_create"], 403)
        self.assertEqual(self.notes["cross_tenant_read"], 404)
        self.assertEqual(self.notes["repeat_transition"], 409)
        rows = self.site.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "published")
        self.assertEqual(rows[0]["tenant"], 101)

    def test_the_contract_was_drafted_then_required_owner_approval(self):
        self.assertEqual(self.project_result.code, "blocked.missing_approved_schema")
        self.assertEqual(self.project_result.details["state"], "preview")
        self.assertFalse(self.blocked_target.exists(), "a blocked run generated a project")
        contract = C.read_contract(self.audit)
        self.assertEqual(C.contract_operations(contract), ["post.create", "post.read", "post.transition", "post.update"])
        requests = {item["type"] for item in self.project_result.details["requests"]}
        self.assertEqual(requests, {"architecture", "schema", "authentication", "integration"})

    def test_the_approved_contract_sealed_and_generated(self):
        self.assertIsNotNone(self.approved_result)
        self.assertTrue(self.approved_result.ok, self.approved_result.to_dict())
        seal = json.loads((self.audit / "app_contract.sealed.json").read_text(encoding="utf-8"))
        self.assertEqual(seal["payload_sha256"], C.payload_hash(C.read_contract(self.audit)))
        for relative in (
            "backend/manage.py",
            "frontend/src/api/client.ts",
            "openapi/openapi.json",
            "README.md",
            ".env.example",
        ):
            self.assertTrue((self.project / relative).exists(), relative)

    def test_the_generated_api_has_only_the_approved_operations(self):
        document = json.loads((self.project / "openapi/openapi.json").read_text(encoding="utf-8"))
        prepared = prepare(self.audit)
        self.assertTrue(prepared.ok, prepared.result.to_dict())
        self.assertEqual(openapi.validate_document(document, prepared.input), ())
        paths = document["paths"]
        methods = {
            method
            for path, item in paths.items()
            if path.startswith("/api/post")
            for method in item
        }
        # Read, create, update and exactly one transition were confirmed; delete
        # never was, so no delete operation may exist anywhere.
        self.assertEqual(methods, {"get", "post", "patch"})
        transitions = [path for path in paths if "/transitions/" in path]
        self.assertEqual(transitions, ["/api/post/{pk}/transitions/publish/"])
        detail = paths["/api/post/{pk}/"]
        self.assertEqual(sorted(detail), ["get", "patch"])

    def test_django_checks_migrations_and_generated_suite(self):
        check = _run([PYTHON, "manage.py", "check"], self.backend, self.env)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        pending = _run([PYTHON, "manage.py", "makemigrations", "--check", "--dry-run"], self.backend, self.env)
        self.assertEqual(pending.returncode, 0, pending.stdout + pending.stderr)
        migrate = _run([PYTHON, "manage.py", "migrate", "--noinput"], self.backend, self.env)
        self.assertEqual(migrate.returncode, 0, migrate.stdout + migrate.stderr)
        suite = _run([PYTHON, "manage.py", "test", "--verbosity", "1"], self.backend, self.env, timeout=300)
        self.assertEqual(suite.returncode, 0, suite.stdout[-6000:] + suite.stderr[-3000:])
        self.assertIn("OK", suite.stderr + suite.stdout)

    @unittest.skipUnless(NPM, "npm is required for the frontend build")
    @unittest.skipUnless(BUILD, "set B235_FRONTEND=1 to run the frontend build")
    def test_the_generated_frontend_builds(self):
        frontend = self.project / "frontend"
        install = _run([NPM, "install", "--no-audit", "--no-fund"], frontend, dict(os.environ), timeout=600)
        self.assertEqual(install.returncode, 0, install.stdout[-3000:] + install.stderr[-3000:])
        build = _run([NPM, "run", "build"], frontend, dict(os.environ), timeout=600)
        self.assertEqual(build.returncode, 0, build.stdout[-4000:] + build.stderr[-3000:])
        self.assertTrue((frontend / "dist/index.html").is_file())

    def test_the_generated_application_works_and_refuses(self):
        migrate = _run([PYTHON, "manage.py", "migrate", "--noinput"], self.backend, self.env)
        self.assertEqual(migrate.returncode, 0, migrate.stdout + migrate.stderr)
        self._seed_users()
        process = subprocess.Popen(
            [PYTHON, "manage.py", "runserver", f"127.0.0.1:{PORT}", "--noreload"],
            cwd=str(self.backend),
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        try:
            self._wait(timeout=60)
            self._flow()
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)

    # ------------------------------------------------------------------ flow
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

        def login(self, username):
            return self.call("POST", "/api/auth/login/", {"username": username, "password": "pw-b235-strong"})

    def _session(self):
        import http.cookiejar

        return self.Session(http.cookiejar.CookieJar())

    def _flow(self):
        anonymous = self._session()
        status, _ = anonymous.call("GET", "/api/post/", csrf=False)
        self.assertEqual(status, 403)

        # CSRF is enforced on the generated backend.
        owner = self._session()
        status, session = owner.login("owner")
        self.assertEqual(status, 200, session)
        status, _ = owner.call("POST", "/api/post/", {"title": "no token"}, csrf=False)
        self.assertEqual(status, 403)

        status, created = owner.call("POST", "/api/post/", {"title": "Release notes"})
        self.assertEqual(status, 201, created)
        self.assertEqual(created["status"], "draft")
        self.assertEqual(created["tenant"], 101)
        self.assertEqual(created["owner"], session["user"]["id"])

        status, listing = owner.call("GET", "/api/post/")
        self.assertEqual((status, listing["count"]), (200, 1))

        status, updated = owner.call("PATCH", f"/api/post/{created['id']}/", {"title": "Release notes v2"})
        self.assertEqual((status, updated["title"]), (200, "Release notes v2"))

        status, _ = owner.call("PATCH", f"/api/post/{created['id']}/", {"owner": 4242, "tenant": 999})
        self.assertEqual(status, 200)
        status, reread = owner.call("GET", f"/api/post/{created['id']}/")
        self.assertEqual(reread["owner"], session["user"]["id"], "ownership must not be client-assignable")
        self.assertEqual(reread["tenant"], 101)

        status, _ = owner.call("POST", f"/api/post/{created['id']}/transitions/publish/")
        self.assertEqual(status, 403, "a non-staff owner may not publish")

        staff = self._session()
        status, _ = staff.login("manager")
        self.assertEqual(status, 200)
        status, published = staff.call("POST", f"/api/post/{created['id']}/transitions/publish/")
        self.assertEqual((status, published["status"]), (200, "published"))
        status, again = staff.call("POST", f"/api/post/{created['id']}/transitions/publish/")
        self.assertEqual(status, 409)
        self.assertEqual(again["error"]["code"], "invalid_transition")

        other = self._session()
        status, _ = other.login("other")
        self.assertEqual(status, 200)
        status, _ = other.call("GET", f"/api/post/{created['id']}/")
        self.assertEqual(status, 404, "cross-tenant read must not resolve")
        status, own = other.call("POST", "/api/post/", {"title": "Another tenant"})
        self.assertEqual((status, own["tenant"]), (201, 202))

        status, listing = other.call("GET", "/api/post/")
        self.assertEqual(listing["count"], 1)
        self.assertNotIn(created["id"], [item["id"] for item in listing["results"]])

        # The generated app persisted the change in its own database.
        connection = sqlite3.connect(self.db)
        try:
            with connection:
                table = connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE '%post%' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()[0][0]
                rows = connection.execute(f"SELECT status FROM {table} ORDER BY id").fetchall()
        finally:
            connection.close()
        self.assertEqual(sorted(row[0] for row in rows), ["draft", "published"])

    def _seed_users(self):
        code = (
            "from apps.accounts.models import User\n"
            "for username, tenant, staff in (('owner', 101, False), ('other', 202, False), ('manager', 101, True)):\n"
            "    user, _ = User.objects.get_or_create(username=username, defaults={'tenant_id': tenant, 'is_staff': staff})\n"
            "    user.tenant_id = tenant\n"
            "    user.is_staff = staff\n"
            "    user.set_password('pw-b235-strong')\n"
            "    user.save()\n"
        )
        completed = _run([PYTHON, "manage.py", "shell", "-c", code], self.backend, self.env)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    unittest.main()
