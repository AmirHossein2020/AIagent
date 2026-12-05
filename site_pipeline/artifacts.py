"""Audit artifacts for one run, all confined to the run's audit directory.

Four artifact classes are kept apart (B2.1.2 §8.1):

* **audit** — written here, under ``audit_dir`` only;
* **staging** — ``output_root/.staging/<id>``, always discarded;
* **published** — ``output_root/<project>``, created by one atomic rename;
* **forbidden** — a generated project written directly under ``output/``.

Every writer resolves its target and refuses to leave ``audit_dir``, so a bug (or
a caller passing a traversal path, or a planted symlink) cannot turn an audit
write into a publication. The three writers that delegate to another module
(``write_plan``, ``write_semantics``, ``write_brief``) assert containment for
every filename that module writes *before* delegating, because those modules
join names onto whatever directory they are given. Screenshot output is created
through :func:`ensure_dir` for the same reason.
"""

import json
from pathlib import Path

from site_semantics import report as semantics_report
from website_inspired.generate import write_artifacts as write_brief_artifacts
from website_plan.report import write_artifacts as write_plan_artifacts


class ArtifactError(OSError):
    """An audit artifact could not be written inside its audit directory."""


# Every filename each delegated writer produces. Declared here so containment is
# checked by this module, not assumed of the module that performs the write.
PLAN_FILES = ("website_plan.json", "website_plan.md", "plan_validation.json")
SEMANTICS_FILES = ("semantics.json", "semantics.md", "decision.json", "decision.md")
BRIEF_FILES = ("website_brief.json", "website_brief.md")


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except (ValueError, OSError):
        return False
    return True


def assert_target(audit_dir, name) -> Path:
    """The resolved target for ``name``, or ``ArtifactError`` if it escapes.

    ``resolve()`` follows symlinks, so a link planted at the target that points
    outside the audit directory is refused rather than written through.
    """
    root = Path(audit_dir)
    target = root / name
    if not _inside(target, root):
        raise ArtifactError(f"{target} is outside the audit directory {root}")
    return target


def ensure_dir(audit_dir, name) -> Path:
    """Create (or reuse) a directory inside the audit root, never outside it.

    Used for ``screenshots/``: the directory is validated before it is created,
    so a symlink at that name pointing elsewhere is refused instead of followed.
    """
    root = Path(audit_dir)
    root.mkdir(parents=True, exist_ok=True)
    target = assert_target(root, name)
    target.mkdir(parents=True, exist_ok=True)
    if not _inside(target, root):  # a link that appeared between check and mkdir
        raise ArtifactError(f"{target} is outside the audit directory {root}")
    return target


def _write_text(audit_dir, name, content) -> Path:
    root = Path(audit_dir)
    root.mkdir(parents=True, exist_ok=True)
    target = assert_target(root, name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def write_text(audit_dir, name, content) -> Path:
    return _write_text(audit_dir, name, content)


def write_json(audit_dir, name, payload) -> Path:
    return _write_text(audit_dir, name, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def write_plan(plan, report, audit_dir) -> dict:
    """``website_plan.json`` / ``.md`` — the plan and how it validates."""
    for name in PLAN_FILES:
        assert_target(audit_dir, name)
    written = write_plan_artifacts(plan, report, audit_dir)
    return {str(path): str(path) for path in (written or [])} if isinstance(written, (list, tuple)) else {}


def write_semantics(analysis, decision, audit_dir) -> dict:
    """``semantics.json/.md`` and ``decision.json/.md``."""
    for name in SEMANTICS_FILES:
        assert_target(audit_dir, name)
    written = semantics_report.write_artifacts(analysis, decision, audit_dir)
    return {name: str(path) for name, path in (written or {}).items()}


def write_brief(brief, audit_dir) -> dict:
    for name in BRIEF_FILES:
        assert_target(audit_dir, name)
    json_path, markdown_path = write_brief_artifacts(brief, audit_dir)
    return {"website_brief.json": json_path, "website_brief.md": markdown_path}


def write_gate(decision, gate, audit_dir) -> dict:
    """``gate.json`` — the decision the pipeline was actually given, and its verdict."""
    path = write_json(
        audit_dir,
        "gate.json",
        {
            "decision": decision,
            "gate": gate.to_dict(),
        },
    )
    return {"gate.json": str(path)}


def write_approval_requests(decision, ledger, identity, audit_dir) -> dict:
    """``approval_requests.json`` — what is approved, and what would be required."""
    path = write_json(
        audit_dir,
        "approval_requests.json",
        {
            "identity": identity.to_dict(),
            "approvals_version": "1.0",
            "decision_state": decision.get("decision_state", ""),
            "architecture": decision.get("architecture", ""),
            "required_capabilities": list(decision.get("required_capabilities") or []),
            "unresolved_requirements": list(decision.get("unresolved_requirements") or []),
            "generation_conditions": list(decision.get("generation_conditions") or []),
            "approved": [item.to_dict() for item in (ledger.assumptions if ledger else [])],
            "rejected": list((ledger.rejected if ledger else []) or []),
            "note": (
                "approval_requests.json is a description, never an approval: only an entry "
                "with explicit_approval: true, a named site and permitted capabilities is used"
            ),
        },
    )
    return {"approval_requests.json": str(path)}


def _result_markdown(result) -> str:
    checks = result.checks or {}
    lines = [
        f"# Reconstruction result: {result.status}",
        "",
        f"- Code: `{result.code}`",
        f"- Exit code: {result.exit_code}",
        f"- Architecture: {result.architecture or 'unknown'}",
        f"- Decision state: {result.decision_state or 'unknown'}",
        f"- Route: `{result.route or 'none'}`",
        f"- Reconstruction: `{result.reconstruction_id or 'unknown'}`",
        f"- Published project: `{result.project_path or 'none'}`",
        "",
        "## Message",
        "",
        result.message or "(none)",
        "",
        "## Checks exercised",
        "",
    ]
    if checks:
        for name in sorted(checks):
            check = checks[name]
            if isinstance(check, dict):
                state = "passed" if check.get("ok") else "failed"
                lines.append(f"- **{name}**: {state}" + (f" — {check.get('detail', '')}" if check.get("detail") else ""))
            else:
                lines.append(f"- **{name}**: {check}")
    else:
        lines.append("None. Nothing was built or verified.")
    if result.details:
        lines += ["", "## Details", "", "```json", json.dumps(result.details, indent=2, ensure_ascii=False), "```"]
    lines.append("")
    return "\n".join(lines)


def write_result(result, audit_dir) -> dict:
    """``result.json`` and ``result.md`` — written last, by the caller."""
    json_path = write_json(audit_dir, "result.json", result.to_dict())
    markdown_path = _write_text(audit_dir, "result.md", _result_markdown(result))
    written = {"result.json": str(json_path), "result.md": str(markdown_path)}
    result.artifacts.update(written)
    return written


__all__ = [
    "ArtifactError",
    "BRIEF_FILES",
    "PLAN_FILES",
    "SEMANTICS_FILES",
    "assert_target",
    "ensure_dir",
    "write_approval_requests",
    "write_brief",
    "write_gate",
    "write_json",
    "write_plan",
    "write_result",
    "write_semantics",
    "write_text",
]
