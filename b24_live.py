"""B2.4 fresh public-URL acceptance runner.

One URL goes through the product's own entry points, in the documented order:

    URL -> fullstack.intake.draft (live crawl, spec, plan, semantics, decision)
        -> frontend_only: website_inspired generates the independent static site
        -> full_stack:    the contract is drafted (nothing approved here)

The runner never supplies facts, observations or approvals, so a public site can
only ever reach the architecture its evidence supports. Every stage that ran is
proved afterwards by b236_live.write_journal, which checks artifacts, not imports.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import b236_live  # noqa: E402
from fullstack import intake  # noqa: E402

PYTHON = str(ROOT / "venv" / "Scripts" / "python.exe")


def _inspection_path(audit_dir):
    direct = Path(audit_dir) / "inspection" / "inspection.json"
    return direct if direct.is_file() else None


def run(url, audit_dir, output_root, project_name, max_pages=8, max_depth=1):
    audit = Path(audit_dir).resolve()
    audit.mkdir(parents=True, exist_ok=True)
    lines = []

    def log(message):
        lines.append(str(message))
        print(message, flush=True)

    drafted = intake.draft(url, audit, log=log)
    b236_live.write_journal(audit, url=url)
    summary = {
        "url": url,
        "audit_dir": str(audit),
        "result": drafted.result.to_dict(),
        "architecture": (drafted.decision or {}).get("architecture", ""),
        "decision_state": (drafted.decision or {}).get("decision_state", ""),
        "rule_id": (drafted.decision or {}).get("rule_id", ""),
        "generation_route": (drafted.decision or {}).get("generation_route", ""),
        "pages": len(((json.loads((_inspection_path(audit) or Path("/dev/null")).read_text(encoding="utf-8")) if _inspection_path(audit) else {}) or {}).get("pages") or []),
        "static_project": "",
        "static_build_ok": False,
        "log": lines,
    }

    if drafted.decision and drafted.decision.get("architecture") != "full_stack":
        inspection = _inspection_path(audit)
        if inspection is not None:
            command = [
                PYTHON,
                "-m",
                "website_inspired",
                str(inspection),
                "--out",
                str(audit),
                "--output-root",
                str(Path(output_root).resolve()),
                "--project-name",
                project_name,
                "--build",
            ]
            completed = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, timeout=1200)
            summary["static_command"] = command
            summary["static_exit"] = completed.returncode
            summary["static_stdout_tail"] = completed.stdout[-3000:]
            summary["static_stderr_tail"] = completed.stderr[-3000:]
            project = Path(output_root).resolve() / project_name
            summary["static_project"] = str(project) if project.is_dir() else ""
            summary["static_build_ok"] = (project / "frontend" / "dist" / "index.html").is_file()

    (audit / "b24_live_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


if __name__ == "__main__":
    url, audit_dir, output_root, project_name = sys.argv[1:5]
    print(json.dumps(run(url, audit_dir, output_root, project_name), indent=2)[:4000])
