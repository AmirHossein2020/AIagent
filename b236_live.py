"""B2.3.6 live-run journal: prove which pipeline stages actually ran.

A stage is only "done" in the report if it left an artifact behind. This module
takes the audit directory an intake wrote and checks, stage by stage, which
artifacts exist and what they contain; it never infers a stage from an import.
"""

import hashlib
import json
from pathlib import Path

STAGES = (
    ("1_url_intake", ()),
    ("2_live_fetch", ("inspection/inspection.json",)),
    ("3_page_inspection", ("inspection/inspection.json",)),
    ("4_evidence", ("inspection/inspection.json", "semantics.json")),
    ("5_analysis", ("semantics.json",)),
    ("6_architecture", ("decision.json",)),
    ("7_contract_draft", ("app_contract.json",)),
    ("8_validation", ("app_contract.hashes.json",)),
    ("9_approval_requests", ("approval_requests.json",)),
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _document(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def journal(audit_dir, url=""):
    """Describe the artifacts of one intake run, with the coverage they record."""
    audit = Path(audit_dir)
    stages = []
    for name, relatives in STAGES:
        if not relatives:
            stages.append({"stage": name, "evidence": "the intake was entered with this URL", "artifacts": []})
            continue
        artifacts, present = [], True
        for relative in relatives:
            path = audit / relative
            if not path.is_file():
                present = False
                continue
            artifacts.append({"path": relative, "bytes": path.stat().st_size, "sha256": _sha256(path)})
        stages.append({"stage": name, "executed": present, "artifacts": artifacts})

    inspection = _document(audit / "inspection" / "inspection.json") or {}
    decision = _document(audit / "decision.json") or {}
    semantics = _document(audit / "semantics.json") or {}
    contract = _document(audit / "app_contract.json")
    pages = inspection.get("pages") or []

    return {
        "url": url,
        "stages": stages,
        "coverage": {
            "pages_inspected": len(pages),
            "pages_failed": sum(1 for page in pages if page.get("status") != 200),
            "page_urls": [page.get("url") for page in pages],
            "evidence_items": len(semantics.get("evidence_index") or {}),
            "capabilities": [item.get("id") for item in semantics.get("capabilities") or []],
        },
        "architecture": {
            "value": decision.get("architecture", ""),
            "state": decision.get("decision_state", ""),
            "rule": decision.get("rule_id", ""),
            "route": decision.get("generation_route", ""),
            "rationale": decision.get("rationale", ""),
        },
        "contract": {
            "written": contract is not None,
            "contract_id": (contract or {}).get("contract_id", ""),
            "resources": [item.get("name") for item in (contract or {}).get("resources") or []],
        },
        "approval_requests_written": (audit / "approval_requests.json").is_file(),
    }


def write_journal(audit_dir, url=""):
    report = journal(audit_dir, url=url)
    target = Path(audit_dir) / "live_stages.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return target, report


__all__ = ["STAGES", "journal", "write_journal"]
