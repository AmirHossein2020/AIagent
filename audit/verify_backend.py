"""Backend and database verification for generated audit projects.

Runs compileall, manage.py check, makemigrations --check, a migrate on an
isolated SQLite file, and the generated backend test suite. Never touches a
user database and never modifies application source.

Usage: python audit/verify_backend.py <project-root> [--json out]
"""

import json
import os
import subprocess
import sys
from pathlib import Path


def run(command, cwd, env=None):
    process = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        env={**os.environ, **(env or {})},
    )
    return {
        "command": " ".join(str(part) for part in command),
        "exit_code": process.returncode,
        "stdout": (process.stdout or "")[-1500:],
        "stderr": (process.stderr or "")[-1500:],
    }


def main(argv):
    project = Path(argv[1]).resolve()
    backend = project / "backend"
    python = sys.executable
    results = []

    results.append(
        run([python, "-m", "compileall", "-q", "apps", "config", "manage.py"], backend)
    )
    results.append(run([python, "manage.py", "check"], backend))
    results.append(run([python, "manage.py", "makemigrations", "--check", "--dry-run"], backend))

    database = project / "audit_isolated.sqlite3"
    if database.exists():
        database.unlink()
    results.append(
        run([python, "manage.py", "migrate", "--noinput"], backend, env={"AUDIT_DB": str(database)})
    )
    results.append(run([python, "manage.py", "test", "--verbosity", "1"], backend))

    summary = {
        "project": str(project),
        "checks": [
            {"step": item["command"], "exit_code": item["exit_code"]} for item in results
        ],
        "passed": all(item["exit_code"] == 0 for item in results),
    }
    for item in results:
        print(f"[{'PASS' if item['exit_code'] == 0 else 'FAIL'}] {item['command']}")
        if item["exit_code"] != 0:
            print((item["stderr"] or item["stdout"])[-800:])
    print(f"backend summary: {'PASS' if summary['passed'] else 'FAIL'}")
    if "--json" in argv:
        target = Path(argv[argv.index("--json") + 1])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"summary": summary, "runs": results}, indent=2), encoding="utf-8")
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
