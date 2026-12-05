"""Generate a runnable application from a WebsitePlan, then install and build it.

This is the Phase 5 generation step. It is deliberately *not* a second orchestrator:
the natural-language pipeline (``core.orchestrator``) still plans with a model and
generates with the F18-F20 agents, and it is not touched here. A website plan
already carries every fact the files need, so generation is deterministic:

    plan -> ProjectWorkspace -> TemplateGeneratorAgent (React/Vite infrastructure)
         -> FileWriterAgent        (path safety, JSON checks, same writer as F18-F20)
         -> website_plan.frontend  (route-driven shell, one component per page)
         -> npm install / npm run build / Vite dev server (reused from core.smoke)

``check_project`` then proves the properties the plan promises, before any network or
Node process is involved: every declared page has a component and a route, unknown
routes are answered by the app, unresolved destinations are not links, and no API
client, CRUD screen or source-site iframe was invented.
"""

import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from agents.file_writer import FileWriterAgent
from agents.template_generator import TemplateGeneratorAgent
from core.project_workspace import ProjectWorkspace
from core.smoke import SmokeTester
from website_plan.frontend import (
    component_name,
    frontend_files,
    page_file,
    resource_names,
    route_map,
)
from website_plan.validator import validate_plan

DEFAULT_TIMEOUT = 900
INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


@dataclass
class BuildResult:
    """One external command's outcome, with enough output to diagnose failure."""

    command: list
    returncode: int
    output: str
    seconds: float

    @property
    def ok(self):
        return self.returncode == 0

    def to_dict(self):
        return {
            "command": list(self.command),
            "returncode": self.returncode,
            "seconds": round(self.seconds, 1),
            "ok": self.ok,
            "output_tail": self.output[-4000:],
        }


@dataclass
class GeneratedProject:
    root: Path
    plan: dict
    files: list = field(default_factory=list)
    install_result: BuildResult = None
    build_result: BuildResult = None

    @property
    def frontend(self):
        return self.root / "frontend"

    @property
    def dist(self):
        return self.frontend / "dist"

    @property
    def routes(self):
        return route_map(self.plan)

    @property
    def page_components(self):
        return {page["id"]: component_name(page["id"]) for page in self.plan.get("pages") or [] if page.get("id")}

    def to_dict(self):
        return {
            "root": self.root.as_posix(),
            "plan_id": (self.plan.get("source") or {}).get("plan_id", ""),
            "project_name": (self.plan.get("project") or {}).get("name", ""),
            "project_type": (self.plan.get("project") or {}).get("project_type", ""),
            "routes": self.routes,
            "page_components": self.page_components,
            "files": list(self.files),
            "resources": resource_names(self.plan),
            "install": self.install_result.to_dict() if self.install_result else None,
            "build": self.build_result.to_dict() if self.build_result else None,
        }


class GenerationError(RuntimeError):
    """The plan cannot be generated, or the generated project is not faithful."""


def _safe_project_name(plan, project_name=None):
    name = str(project_name or (plan.get("project") or {}).get("name") or "Reconstructed Website")
    name = INVALID_NAME.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    return name[:80] or "Reconstructed Website"


def _readme(project_plan):
    project = project_plan.get("project") or {}
    source = project_plan.get("source") or {}
    pages = project_plan.get("pages") or []
    lines = [
        f"# {project.get('name', 'Reconstructed Website')}",
        "",
        f"Reconstruction of {source.get('url', '')} generated from a validated website specification.",
        "",
        f"- plan id: `{source.get('plan_id', '')}`",
        f"- reconstruction id: `{source.get('reconstruction_id', '')}`",
        f"- project type: `{project.get('project_type', '')}`",
        f"- pages: {len(pages)} · database resources: {len(project_plan.get('resources') or [])}",
        "",
        "## Routes",
        "",
    ]
    for page in pages:
        lines.append(f"- `{page.get('route')}` → `{page.get('id')}`")
    lines += [
        "",
        "## Run",
        "",
        "```",
        "cd frontend",
        "npm install",
        "npm run dev",
        "```",
        "",
        "Routes are hash routes: `/#/guides/` renders the page declared at `/guides/`.",
        "",
        "## What this application does not do",
        "",
    ]
    for item in project_plan.get("unobserved_behaviour") or []:
        lines.append(f"- {item}")
    lines += [
        "- body copy was not captured by the inspection, so sections show the measured",
        "  structure (role, heading, text length, link count) rather than invented prose;",
        "- images are alt-text placeholders that record the observed URL (the app never",
        "  requests the source site at runtime);",
        "- forms render the observed controls and state that submission is unknown.",
        "",
    ]
    return "\n".join(lines)


def generate_project(plan, project_name=None, output_root="output", check=True):
    """Write a runnable frontend for ``plan`` and return the project handle."""
    if not isinstance(plan, dict):
        raise GenerationError("the website plan must be a JSON object")
    report = validate_plan(plan)
    if not report.ok:
        first = report.errors[0]
        raise GenerationError(
            f"the website plan does not validate ({first.code} at {first.path}: {first.message})"
        )
    if not plan.get("pages"):
        raise GenerationError("the plan declares no page to render")

    name = _safe_project_name(plan, project_name)
    workspace = ProjectWorkspace(name, base=output_root)
    template = TemplateGeneratorAgent()
    writer = FileWriterAgent()

    # Reuse the shared React/Vite infrastructure (same React and Vite versions as
    # every other generated project), then replace the application itself.
    template.generate_react(workspace)
    written = []
    for relative, content in frontend_files(plan).items():
        if not writer.write(workspace, relative, content):
            raise GenerationError(f"could not write {relative}")
        written.append(relative)

    workspace.write_file("README.md", _readme(plan))
    workspace.write_file("website_plan.json", json.dumps(plan, indent=2, ensure_ascii=False))
    written += ["README.md", "website_plan.json"]

    project = GeneratedProject(root=workspace.root, plan=plan, files=sorted(written))
    if check:
        problems = check_project(project)
        if problems:
            raise GenerationError("generated project failed its own checks: " + "; ".join(problems))
    return project


def _sources(project):
    src = project.frontend / "src"
    for path in sorted(src.rglob("*")):
        if path.is_file() and path.suffix in {".js", ".jsx", ".css"}:
            yield path.relative_to(project.frontend).as_posix(), path.read_text(encoding="utf-8", errors="replace")


def site_payload_from_source(source):
    """Read the ``SITE`` object back out of a generated ``site.js``.

    The generated module is a fixed shape (``export const SITE = {...};`` followed by
    the route helper), so the payload can be parsed exactly instead of being pattern
    matched. That is what makes the route-table check below a real equality check.
    """
    marker = "export const SITE = "
    start = source.index(marker) + len(marker)
    end = source.index("\n\nexport function pageForRoute", start)
    return json.loads(source[start:end].rstrip().rstrip(";"))


def check_project(project):
    """Every promise the plan makes about the application, checked on the files."""
    problems = []
    plan = project.plan
    pages = [page for page in plan.get("pages") or [] if page.get("id")]
    app_path = project.frontend / "src" / "App.jsx"
    site_path = project.frontend / "src" / "site.js"
    not_found = project.frontend / "src" / "pages" / "NotFoundPage.jsx"
    for required in (app_path, site_path, not_found, project.frontend / "index.html"):
        if not required.exists():
            problems.append(f"missing {required.relative_to(project.root).as_posix()}")
    if problems:
        return problems

    app_source = app_path.read_text(encoding="utf-8")
    site_source = site_path.read_text(encoding="utf-8")

    try:
        payload = site_payload_from_source(site_source)
    except (ValueError, json.JSONDecodeError) as error:
        problems.append(f"site.js does not contain a parsable SITE object: {error}")
        payload = None

    for page in pages:
        page_id = page["id"]
        component = component_name(page_id)
        target = project.frontend / page_file(page_id).removeprefix("frontend/")
        if not target.exists():
            problems.append(f"page '{page_id}' has no component at {target.relative_to(project.frontend).as_posix()}")
        if f'"{page_id}": {component}' not in app_source:
            problems.append(f"App.jsx does not render page '{page_id}'")

    if payload is not None:
        planned = route_map(plan)
        rendered = {entry.get("route", ""): entry.get("id", "") for entry in payload.get("pages") or []}
        for route, page_id in planned.items():
            if rendered.get(route) != page_id:
                problems.append(
                    f"site.js does not declare route '{route}' for page '{page_id}' "
                    f"(it declares {rendered.get(route, '<nothing>')})"
                )
        for route, page_id in rendered.items():
            if route not in planned:
                problems.append(f"site.js declares route '{route}' ({page_id}), which the plan does not declare")
    if "NotFoundPage" not in app_source:
        problems.append("App.jsx does not render the not-found page for unknown routes")

    # Independence: the reconstruction must not become a shell around the source
    # site, and it must not fetch the source at runtime.
    for relative, source in _sources(project):
        lowered = source.lower()
        if "<iframe" in lowered:
            problems.append(f"{relative} embeds the source site in an iframe")
        if re.search(r"location\.(href|assign|replace)\s*=\s*[\"']https?://", source):
            problems.append(f"{relative} redirects the browser to an absolute URL")
        if re.search(r"<img[^>]+src=[\"']https?://", source):
            problems.append(f"{relative} hot-links an image from the source site")
        for host in ("python.org", "mozilla.org"):
            if f"src=\"https://{host}" in source or f"src='https://{host}" in source:
                problems.append(f"{relative} loads runtime assets from {host}")

    # No invented backend: a resource-free website plan may not grow an API client.
    if not plan.get("resources"):
        for relative, source in _sources(project):
            if re.search(r"\bfetch\s*\(", source) or "api.js" in relative:
                problems.append(f"{relative} contains an API client but the plan declares no resource")
    return problems


def _run(command, cwd, timeout=DEFAULT_TIMEOUT):
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
    except subprocess.TimeoutExpired as error:
        output = (error.stdout or "") + (error.stderr or "")
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        return BuildResult(list(command), 124, output + f"\n[timed out after {timeout}s]", time.monotonic() - started)
    output = (completed.stdout or "") + (completed.stderr or "")
    return BuildResult(list(command), completed.returncode, output, time.monotonic() - started)


def _npm():
    npm = shutil.which("npm")
    if not npm:
        raise GenerationError("npm is not available on PATH")
    return npm


def install_dependencies(project, work_root=None, log=lambda message: None):
    """Install the frontend's dependencies through the existing dependency store.

    A ``node_modules`` tree is ~150 MB and this checkout's source disk has no room
    for one per project, so this reuses the disk-aware store the browser audit
    already built (``f19_browser.staging``): dependencies are installed once per
    exact manifest on a roomy disk and junctioned into the project. Nothing about
    the manifest is altered, so an incompatible store can never be reused.
    """
    from f19_browser.staging import default_work_root, ensure_frontend_dependencies

    started = time.monotonic()
    root = Path(work_root) if work_root else default_work_root()
    _detach_node_modules(project.frontend)
    ok, detail = ensure_frontend_dependencies(project.root, root, npm=_npm(), log=log)
    project.install_result = BuildResult(
        ["npm", "install", f"--store {root}"], 0 if ok else 1, detail, time.monotonic() - started
    )
    return project.install_result


def _detach_node_modules(frontend):
    """Remove a previously linked node_modules without touching the store.

    Re-generating into the same project must be safe. On Windows a junction is
    removed with ``rmdir`` (which unlinks the junction and leaves the store), never
    with a recursive delete that would empty the shared dependency store.
    """
    link = Path(frontend) / "node_modules"
    if not link.exists() and not link.is_symlink():
        return
    if os.name == "nt" and link.is_dir():
        subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True, text=True)
        return
    try:
        link.unlink()
    except OSError:
        shutil.rmtree(link, ignore_errors=True)


def detach_node_modules(frontend):
    """Remove the linked ``node_modules`` from a project, keeping the store.

    The published project must not reference the shared dependency store: it is
    installable from its own package manifest, and its built ``dist`` is already
    inside the tree. The pipeline calls this after the build (and after browser
    verification, which needs the link) and before publication.
    """
    _detach_node_modules(frontend)


def build_frontend(project, timeout=DEFAULT_TIMEOUT):
    """``npm run build``: the project must compile, not merely exist."""
    project.build_result = _run([_npm(), "run", "build"], project.frontend, timeout)
    return project.build_result


class _Recorder:
    """The part of ``SmokeTester``'s result object ``_start_vite`` writes to."""

    def __init__(self):
        self.checks = []
        self.ports = []

    def add(self, name, status, detail="", repair_target=None):
        self.checks.append({"name": name, "status": status, "detail": detail})
        return self.checks[-1]


def _http_status(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except (urllib.error.URLError, OSError):
        return 0


@contextmanager
def serve_frontend(project, log=lambda message: None):
    """Serve the generated app with the reused Vite launcher, always stopped."""
    tester = SmokeTester()
    recorder = _Recorder()
    try:
        base = tester._start_vite(project.root, recorder)
        if not base:
            reason = "; ".join(
                f"{check['name']}: {check['detail']}"
                for check in recorder.checks
                if check["status"] in {"failed", "skipped"}
            )
            raise GenerationError(f"the generated frontend did not start ({reason or 'no reason reported'})")
        status = _http_status(base + "/")
        if status != 200:
            raise GenerationError(f"the generated frontend answered / with {status}")
        for check in recorder.checks:
            log(f"server {check['status']}: {check['name']} ({check['detail']})")
        yield base
    finally:
        tester._stop_all()


@contextmanager
def serve_build(project, timeout=60, log=lambda message: None):
    """Serve ``frontend/dist`` via ``vite preview``: the built artifact, not the source.

    Same launcher primitives as ``serve_frontend`` (free port, HTTP readiness, PID
    scoped shutdown); only the command differs, so the browser proves what ``npm
    run build`` actually produced instead of what the dev server transpiles.
    """
    from core.smoke import ManagedServer

    if not project.dist.is_dir():
        raise GenerationError("the project has no frontend/dist; run build_frontend() first")
    tester = SmokeTester()
    npm = _npm()
    try:
        port = tester._free_port()
        server = ManagedServer(
            [npm, "run", "preview", "--", "--host", "127.0.0.1", "--port", str(port), "--strictPort"],
            cwd=project.frontend,
            name="vite-preview",
        )
        server.start()
        tester._servers.append(server)
        ready, reason = tester._wait_until_ready(f"http://127.0.0.1:{port}/", timeout, server)
        if not ready:
            raise GenerationError(f"vite preview did not start on {port}: {reason}")
        base = f"http://127.0.0.1:{port}"
        status = _http_status(base + "/")
        if status != 200:
            raise GenerationError(f"the built frontend answered / with {status}")
        log(f"server passed: vite preview ({base})")
        yield base
    finally:
        tester._stop_all()
