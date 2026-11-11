"""Audit-only shims. Production code is never modified.

Each shim works around a defect found by this audit so the remaining stages can
still be exercised and measured. Every shim is documented in
DOMAIN_QUALITY_AUDIT_REPORT.md together with the un-shimmed reproduction.
"""

import re
from pathlib import Path


def _completed_is_only_an_enum_value(errors, contract, backend, frontend, check_frontend):
    """DEFECT A1 workaround.

    agents/domain_validator._reject_unrequested_fields flags the *word*
    `completed` anywhere in backend source, so a legitimate choice value such as
    appointment status "completed" aborts the stage. This version only reports
    an actual undeclared model field or serializer field named `completed`.
    """
    names = {field.name for resource in contract.resources for field in resource.fields}
    if "completed" in names:
        return
    offenders = []
    for path in Path(backend).rglob("models.py"):
        source = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"^\s{4}completed\s*=\s*models\.", source, re.M):
            offenders.append(path.name)
    for path in Path(backend).rglob("serializers.py"):
        source = path.read_text(encoding="utf-8", errors="ignore")
        match = re.search(r"fields\s*=\s*\[(.*?)\]", source, re.S)
        if match and re.search(r"[\"']completed[\"']", match.group(1)):
            offenders.append(path.name)
    # The frontend scan is intentionally omitted in the shim: a status <select>
    # legitimately renders the option "completed", and the raw word cannot
    # distinguish that from a leftover Todo property.
    if offenders:
        errors.append(f"{offenders[0]} contains the unrequested field 'completed'")


def install(module=None):
    """Replace the over-broad conformance checks with the shimmed versions."""
    import agents.domain_validator as validator

    def patched_reject(errors, contract, backend, frontend, check_frontend):
        _completed_is_only_an_enum_value(
            errors, contract, Path(backend), Path(frontend), check_frontend
        )

    validator._reject_unrequested_fields = patched_reject

    original = validator.validate_domain_conformance

    def patched_conformance(project_root, contract, areas=("backend", "frontend")):
        errors = original(project_root, contract, areas)
        declared = {field.name for resource in contract.resources for field in resource.fields}
        if "completed" in declared:
            return errors
        # The frontend scan matches the raw word, including a legitimate status
        # choice value; real Todo residue is still caught by the backend check.
        return [
            error
            for error in errors
            if not ("unrequested field 'completed'" in error and error.startswith("frontend for"))
        ]

    validator.validate_domain_conformance = patched_conformance
