"""Stage a generated project on a work disk and reuse compatible dependencies.

Two problems make a naive "install next to the source" unusable here:

* the source disk is nearly full, and one ``node_modules`` tree per project does
  not fit next to the others;
* installing for every run wastes minutes on identical manifests.

So a project is copied to a work root (a different disk when one has room),
and its frontend dependencies come from a store keyed by the exact
``package.json`` + ``package-lock.json`` content. A store is only ever reused
for the same key, so incompatible manifests can never share it.

The source project is never written to: staging copies, it does not move.
"""

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

EXCLUDED = {"node_modules", "dist", "__pycache__", "venv", ".venv", ".git", "db.sqlite3"}
MIN_FREE_BYTES = 3 * 1024 ** 3
INSTALL_TIMEOUT = 900


def _free_bytes(path):
    target = Path(path)
    while not target.exists() and target.parent != target:
        target = target.parent
    try:
        return shutil.disk_usage(target).free
    except OSError:
        return 0


def default_work_root():
    """A work root with room for node_modules, preferring another disk."""
    override = os.environ.get("F19_WORK_ROOT")
    if override:
        Path(override).mkdir(parents=True, exist_ok=True)
        return Path(override)
    candidates = [Path("D:/f19_work"), Path("E:/f19_work"), Path("F:/f19_work")]
    for candidate in candidates:
        if Path(candidate.drive).exists() and _free_bytes(candidate) >= MIN_FREE_BYTES:
            candidate.mkdir(parents=True, exist_ok=True)
            return candidate
    fallback = Path(os.environ.get("TEMP", "/tmp")) / "f19_work"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def _ignore(_directory, names):
    return [name for name in names if name in EXCLUDED]


def stage_project(source, work_root, slug):
    """Copy a generated project to ``work_root`` and return the staged root."""
    source = Path(source)
    destination = Path(work_root) / "staged" / slug
    if destination.exists():
        shutil.rmtree(destination, ignore_errors=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, ignore=_ignore)
    return destination


def dependency_key(frontend):
    """A hash of the exact dependency declaration of a staged frontend."""
    digest = hashlib.sha256()
    for name in ("package.json", "package-lock.json"):
        path = Path(frontend) / name
        digest.update(name.encode("utf-8"))
        digest.update(path.read_bytes() if path.exists() else b"")
    return digest.hexdigest()[:16]


def _link(target, link):
    """Make ``link`` point at ``target``; junction on Windows, symlink elsewhere."""
    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            text=True,
        )
        return result.returncode == 0
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except OSError:
        return False


def _unlink(link):
    link = Path(link)
    if not link.exists() and not link.is_symlink():
        return
    if os.name == "nt" and link.is_dir():
        subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True, text=True)
        return
    try:
        link.unlink()
    except OSError:
        shutil.rmtree(link, ignore_errors=True)


def _install(manifest_dir, npm):
    command = [npm, "install", "--no-audit", "--no-fund", "--prefer-offline"]
    result = subprocess.run(
        command,
        cwd=manifest_dir,
        capture_output=True,
        text=True,
        timeout=INSTALL_TIMEOUT,
    )
    return result.returncode == 0, (result.stderr or result.stdout or "").strip()


def ensure_frontend_dependencies(staged, work_root, npm=None, log=None):
    """Install (once per manifest) or link the frontend's node_modules.

    Returns ``(ok, detail)``. Never reuses a store whose key does not match the
    staged manifest, and never installs over a source project.
    """
    frontend = Path(staged) / "frontend"
    manifest = frontend / "package.json"
    if not manifest.exists():
        return False, "the project has no frontend/package.json"
    npm = npm or shutil.which("npm")
    if not npm:
        return False, "npm is not available"
    key = dependency_key(frontend)
    store = Path(work_root) / "_deps" / key
    node_modules = store / "node_modules"
    if not node_modules.is_dir():
        store.mkdir(parents=True, exist_ok=True)
        for name in ("package.json", "package-lock.json"):
            if (frontend / name).exists():
                shutil.copy2(frontend / name, store / name)
        if log:
            log(f"installing frontend dependencies for {key} (one time per manifest)")
        ok, detail = _install(store, npm)
        if not ok:
            return False, f"npm install failed for {key}: {detail[-1500:]}"
    link = frontend / "node_modules"
    if link.exists():
        shutil.rmtree(link, ignore_errors=True)
    if _link(node_modules, link):
        return True, f"linked dependencies {key} from {store}"
    if log:
        log(f"could not link {store}, copying instead")
    shutil.copytree(node_modules, link, symlinks=True)
    return True, f"copied dependencies {key}"


def release_staged(staged):
    """Remove a staged project, unlinking its dependency link first."""
    staged = Path(staged)
    node_modules = staged / "frontend" / "node_modules"
    if node_modules.exists() or node_modules.is_symlink():
        _unlink(node_modules)
    shutil.rmtree(staged, ignore_errors=True)


def purge_dependency_store(work_root):
    store = Path(work_root) / "_deps"
    shutil.rmtree(store, ignore_errors=True)


def python_executable():
    return sys.executable
