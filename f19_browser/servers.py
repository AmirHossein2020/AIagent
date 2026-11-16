"""Run a staged project's backend and frontend, and always shut them down.

This does not re-implement process management: ``core.smoke.SmokeTester``
already starts a generated Django project against an isolated SQLite file,
picks free ports, retries a busy port, waits for readiness and kills its own
process tree by PID (never by name pattern). The browser layer reuses those
methods with a small result shim.
"""

import shutil
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from core.smoke import SmokeTester


class _Recorder:
    """The minimum of SmokeTester's result object: checks and ports."""

    def __init__(self):
        self.checks = []
        self.ports = []

    def add(self, name, status, detail="", repair_target=None):
        self.checks.append({"name": name, "status": status, "detail": detail})
        return self.checks[-1]


@dataclass
class Servers:
    api_url: str
    web_url: str
    ports: list = field(default_factory=list)
    checks: list = field(default_factory=list)

    def to_dict(self):
        return {"api_url": self.api_url, "web_url": self.web_url, "ports": self.ports, "checks": self.checks}


class ServersUnavailable(RuntimeError):
    def __init__(self, reason, checks=()):
        super().__init__(reason)
        self.reason = reason
        self.checks = list(checks)


def _http_status(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except (urllib.error.URLError, OSError):
        return 0


class ProjectServers:
    """Context manager: migrate, serve the API, serve the frontend, stop both."""

    def __init__(self, staged, contract, python=None, npm=None, log=None):
        self.staged = Path(staged)
        self.contract = contract
        self.python = python or sys.executable
        self.npm = npm or shutil.which("npm")
        self.log = log or (lambda message: None)
        self.tester = SmokeTester(python=self.python, npm=self.npm)
        self.result = _Recorder()
        self.servers = None

    # ------------------------------------------------------------ lifecycle
    def __enter__(self):
        runtime = self.staged / "f19_runtime"
        runtime.mkdir(exist_ok=True)
        api_base = self.tester._start_django(self.staged, runtime, self.contract, self.result)
        if not api_base:
            self.tester._stop_all()
            reason = "; ".join(
                f"{check['name']}: {check['detail']}" for check in self.result.checks
                if check["status"] == "failed"
            )
            raise ServersUnavailable(f"backend did not start ({reason})", self.result.checks)
        api_port = int(api_base.rsplit(":", 1)[1])
        web_base = self.tester._start_vite(self.staged, self.result, api_target_port=api_port)
        if not web_base:
            self.tester._stop_all()
            reason = "; ".join(
                f"{check['name']}: {check['detail']}" for check in self.result.checks
                if check["status"] == "failed"
            )
            raise ServersUnavailable(f"frontend did not start ({reason})", self.result.checks)

        # Readiness is HTTP readiness, not a banner: the page must serve HTML
        # and the API must answer its collection route.
        status = _http_status(web_base + "/")
        if status != 200:
            self.tester._stop_all()
            raise ServersUnavailable(f"frontend answered / with {status}", self.result.checks)
        collection = getattr(self.contract.resources[0], "api_path", "")
        if collection and _http_status(f"{api_base}/api/{collection}/") >= 500:
            self.tester._stop_all()
            raise ServersUnavailable("API collection route returned 5xx", self.result.checks)

        self.servers = Servers(
            api_url=api_base,
            web_url=web_base,
            ports=list(self.result.ports),
            checks=list(self.result.checks),
        )
        for check in self.result.checks:
            self.log(f"server {check['status']}: {check['name']} ({check['detail']})")
        return self.servers

    def __exit__(self, *exc_info):
        self.tester._stop_all()
        return False
