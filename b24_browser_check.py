"""Browser verification of one generated application: log in, create, mobile layout.

    python b24_browser_check.py commerce

Runs the real generated frontend (Vite dev server, its /api proxy) against the real
generated backend, with Chromium. Screenshots and console output are written under
``b24_audit/`` so the report cites files, not impressions.
"""

import json
import os
import shutil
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
from playwright.sync_api import sync_playwright  # noqa: E402

PYTHON = str(ROOT / "venv" / "Scripts" / "python.exe")
NPM = shutil.which("npm") or r"C:\Program Files\nodejs\npm.CMD"
PASSWORD = "pw-b24-strong"


def _run(command, cwd, env, timeout=300):
    return subprocess.run(command, cwd=str(cwd), env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def _free_port(port):
    """A killed npm wrapper leaves its Vite child listening, so the next run would
    silently load the previous application's frontend against this backend."""
    listing = subprocess.run(
        ["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace"
    ).stdout
    for line in listing.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == "TCP" and parts[1].endswith(":" + str(port)) and parts[3] == "LISTENING":
            subprocess.run(["taskkill", "/F", "/T", "/PID", parts[4]], capture_output=True)


def _wait(url, seconds=60):
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except urllib.error.HTTPError:
            return True
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    return False


def check(name):
    scenario = S.SCENARIOS[name]
    project = ROOT / "output" / "b24" / "B24 {} {}".format(scenario["title"], scenario["label"])
    backend = project / "backend"
    frontend = project / "frontend"
    tenant = scenario["ownership"]["kind"] in ("tenant", "tenant_owner")
    user = "carol" if name == "admin" else "owner"

    root = Path(tempfile.mkdtemp(prefix="b24-browser-"))
    database = root / "app.sqlite3"
    env = dict(os.environ)
    env.update({
        "PYTHONIOENCODING": "utf-8",
        "DJANGO_SECRET_KEY": "b24-browser",
        # The generated settings allow the Vite dev origin only in development
        # (config/settings.py CSRF_TRUSTED_ORIGINS), which is what this browser
        # check represents: a developer running the generated app locally.
        "DJANGO_DEBUG": "1",
        "DJANGO_DB_PATH": str(database),
        "DJANGO_ALLOWED_HOSTS": "127.0.0.1,localhost",
        "PYTHONPATH": str(backend),
    })
    report = {"scenario": name, "project": str(project), "results": {}, "console": [], "page_errors": []}

    migrate = _run([PYTHON, "manage.py", "migrate", "--noinput"], backend, env)
    report["results"]["migrate"] = migrate.returncode == 0

    for username, tenant_id, staff in (("owner", 101, False), ("carol", 101, True)):
        defaults = "{'is_staff': %s}" % staff
        if tenant:
            defaults = "{'is_staff': %s, 'tenant_id': %s}" % (staff, tenant_id)
        code = (
            "from apps.accounts.models import User\n"
            f"u, _ = User.objects.get_or_create(username='{username}', defaults={defaults})\n"
            f"u.is_staff = {staff}\n"
            f"u.set_password('{PASSWORD}')\n"
            + ("u.tenant_id = %s\n" % tenant_id if tenant else "")
            + "u.save()\n"
        )
        seeded = _run([PYTHON, "manage.py", "shell", "-c", code], backend, env)
        report["results"]["seed_" + username] = seeded.returncode == 0

    _free_port(8000)
    _free_port(5173)
    api = subprocess.Popen([PYTHON, "manage.py", "runserver", "127.0.0.1:8000", "--noreload"],
                           cwd=str(backend), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    web = subprocess.Popen([NPM, "run", "dev", "--", "--port", "5173", "--strictPort"],
                           cwd=str(frontend), env=dict(os.environ), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, stdin=subprocess.DEVNULL)
    shots = ROOT / "b24_audit" / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    try:
        report["results"]["api_ready"] = _wait("http://127.0.0.1:8000/api/auth/csrf/")
        report["results"]["frontend_ready"] = _wait("http://127.0.0.1:5173/")
        with sync_playwright() as playwright:
            # Playwright's bundled browser is not installed on this machine; the
            # installed Chrome is the supported Chromium build here.
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.on("console", lambda message: report["console"].append(
                {"type": message.type, "text": message.text[:300]}))
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)[:300]))
            page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
            page.fill("input[autocomplete=username]", user)
            page.fill("input[type=password]", PASSWORD)
            page.click("button[type=submit]")
            try:
                page.wait_for_selector("text=Sign out", timeout=15000)
            except Exception:
                report["login_body"] = page.inner_text("body")[:800]
                page.screenshot(path=str(shots / (name + "-login-failed.png")), full_page=True)
                raise
            report["results"]["login_rendered"] = True
            page.wait_for_selector("form.form", timeout=15000)
            for field in page.locator("form.form input[type=text]").all():
                field.fill("Browser check")
            for field in page.locator("form.form input[type=number]").all():
                field.fill("3")
            for field in page.locator("form.form input[type=date]").all():
                field.fill("2026-12-21")
            for field in page.locator("form.form textarea").all():
                field.fill("Browser check")
            page.click("form.form button[type=submit]")
            page.wait_for_timeout(2500)
            saved = page.locator("text=Saved.").count() >= 1
            report["results"]["create_via_ui"] = saved
            report["alerts"] = page.locator("[role=alert]").all_inner_texts()
            report["form_html"] = page.locator("form.form").inner_html()[:1200]
            if not saved:
                page.screenshot(path=str(shots / (name + "-create-failed.png")), full_page=True)
            report["results"]["row_visible"] = page.locator("ul.rows li").count() >= 1
            desktop = shots / (name + "-desktop.png")
            page.screenshot(path=str(desktop), full_page=True)
            report["results"]["desktop_screenshot"] = str(desktop)
            report["results"]["desktop_overflow"] = page.evaluate(
                "document.documentElement.scrollWidth > document.documentElement.clientWidth")
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(600)
            report["results"]["mobile_overflow"] = page.evaluate(
                "document.documentElement.scrollWidth > document.documentElement.clientWidth")
            mobile = shots / (name + "-mobile.png")
            page.screenshot(path=str(mobile), full_page=True)
            report["results"]["mobile_screenshot"] = str(mobile)
            browser.close()
    finally:
        for process in (web, api):
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
    return report


if __name__ == "__main__":
    result = check(sys.argv[1])
    out = ROOT / "b24_audit" / ("browser_" + sys.argv[1] + ".json")
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result["results"], indent=2))
    errors = [item for item in result["console"] if item["type"] == "error"]
    print("console_errors", json.dumps(errors))
    print("page_errors", json.dumps(result["page_errors"]))
