"""Deterministic validation for generated projects."""

from pathlib import Path
import json
import re
import shutil
import subprocess
import sys

from core.requirements import normalize_requirements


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
        if "syntax error" in text or "transform failed" in text:
            return "SYNTAX_ERROR"
        if "package.json" in text or "npm error" in text:
            return "PACKAGE_JSON_ERROR"
        if "npm run build" in text or "vite" in text or "build failed" in text:
            return "NPM_BUILD_ERROR"
        if "no such file" in text or "missing" in text:
            return "MISSING_FILE"
        if "django" in text or "manage.py" in text:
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
    def _command(command, cwd):
        try:
            return subprocess.run(command, cwd=cwd, capture_output=True, text=True)
        except OSError as error:
            return type("Result", (), {"returncode": 1, "stdout": "", "stderr": str(error)})()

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
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], backend
        )
        if install.returncode:
            return self._fail("backend/dependencies", install.stderr or install.stdout)
        check = self._command([sys.executable, "manage.py", "check"], backend)
        if check.returncode:
            output = check.stderr or check.stdout
            return self._fail(self._source_scope(backend, output, "backend/manage.py"), output)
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
        npm = shutil.which("npm")
        if not npm:
            return self._fail("frontend", "npm is not available; cannot run frontend build")
        # Install only when dependencies are absent; then always run the real build.
        if not (frontend / "node_modules").exists():
            install = self._command([npm, "install"], frontend)
            if install.returncode:
                return self._fail("frontend/dependencies", install.stderr or install.stdout)
        build = self._command([npm, "run", "build"], frontend)
        if build.returncode:
            return self._fail("frontend/build", build.stderr or build.stdout)
        return True

    def validate(self, project_root, targets=("backend", "frontend")):
        self.last_error = None
        targets = set(targets)
        if "backend" in targets and not self.validate_backend(project_root):
            return False
        if "frontend" in targets and not self.validate_frontend(project_root):
            return False
        return True
