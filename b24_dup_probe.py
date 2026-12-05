"""Reproduce the repeated-POST hang and capture the server's own log.

    python b24_dup_probe.py "B24 Lantern Goods Order" order 8811
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = str(ROOT / "venv" / "Scripts" / "python.exe")
PASSWORD = "pw-b24-strong"
project = ROOT / "output" / "b24" / sys.argv[1]
resource = sys.argv[2]
port = sys.argv[3]
base = "http://127.0.0.1:" + port

root = Path(tempfile.mkdtemp(prefix="b24-dup-"))
env = dict(os.environ)
env.update(
    {
        "PYTHONIOENCODING": "utf-8",
        "DJANGO_SECRET_KEY": "b24-dup-probe",
        "DJANGO_DEBUG": "0",
        "DJANGO_DB_PATH": str(root / "app.sqlite3"),
        "DJANGO_ALLOWED_HOSTS": "127.0.0.1,localhost",
        "PYTHONPATH": str(project / "backend"),
    }
)

backend = project / "backend"
for command in (["manage.py", "migrate", "--noinput"],):
    done = subprocess.run([PYTHON] + command, cwd=str(backend), env=env, capture_output=True, text=True)
    print("migrate", done.returncode)

seed = (
    "from apps.accounts.models import User\n"
    "u, _ = User.objects.get_or_create(username='owner')\n"
    "u.set_password('" + PASSWORD + "')\n"
    "if any(f.name == 'tenant_id' for f in User._meta.fields):\n"
    "    u.tenant_id = 101\n"
    "u.save()\n"
)
done = subprocess.run([PYTHON, "manage.py", "shell", "-c", seed], cwd=str(backend), env=env, capture_output=True, text=True)
print("seed", done.returncode, done.stderr[-500:])

log = open(root / "server.log", "w", encoding="utf-8")
server = subprocess.Popen(
    [PYTHON, "manage.py", "runserver", "127.0.0.1:" + port, "--noreload"],
    cwd=str(backend), env=env, stdout=log, stderr=subprocess.STDOUT, text=True,
)
time.sleep(3)


class Client:
    def __init__(self):
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())

    def token(self):
        self.opener.open(base + "/api/auth/csrf/", timeout=10)
        for handler in self.opener.handlers:
            if hasattr(handler, "cookiejar"):
                for cookie in handler.cookiejar:
                    if cookie.name == "csrftoken":
                        return cookie.value
        return ""

    def post(self, path, body):
        request = urllib.request.Request(
            base + path, data=json.dumps(body).encode(), method="POST",
            headers={"Content-Type": "application/json", "X-CSRFToken": self.token()},
        )
        started = time.time()
        try:
            response = self.opener.open(request, timeout=25)
            return response.status, round(time.time() - started, 2), response.read().decode()[:200]
        except urllib.error.HTTPError as error:
            return error.code, round(time.time() - started, 2), error.read().decode()[:200]
        except Exception as error:  # noqa: BLE001
            return type(error).__name__, round(time.time() - started, 2), ""


client = Client()
status, elapsed, raw = client.post("/api/auth/login/", {"username": "owner", "password": PASSWORD})
print("login", status, elapsed)
body = {"title": "Probe", "product": "Probe product", "quantity": 2, "service": "Probe", "date": "2026-12-20", "name": "Probe"}
for attempt in (1, 2, 3):
    print("create", attempt, client.post("/api/{}/".format(resource), body))

server.terminate()
try:
    server.wait(timeout=10)
except subprocess.TimeoutExpired:
    server.kill()
log.close()
print("---- server log ----")
print((root / "server.log").read_text(encoding="utf-8", errors="replace")[-3000:])
