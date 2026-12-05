"""The contract layer's result vocabulary.

The pipeline already owns one closed set of result codes (:mod:`site_pipeline.result`)
and one exit-code contract (ok 0, blocked 2, refused 3, failed 4). This module
does not create a second vocabulary: it names the *seven reserved codes* that
B2.3.2 is responsible for producing, and returns them in the same shape the
pipeline already uses.

Each reserved code has exactly one meaning, taken from the decision register
(D13):

======================  ==============================================================
code                    condition
======================  ==============================================================
failed.plan_hash_missing    an approval record carries no ``plan_sha256``
blocked.plan_hash_required  approvals exist but none is bound to the current plan
refused.stale_plan          an approval's plan/payload hash is not the current one
refused.schema_invalid      the contract is structurally wrong or outside a closed
                            vocabulary
refused.schema_conflict     the contract is well-formed but contradicts the plan it
                            claims to come from
blocked.missing_approved_schema  a resource or workflow in scope has no covering
                            approval
blocked.missing_access_model     a resource declares no ``access.read``/``access.write``
======================  ==============================================================

A result is never raised; callers branch on ``status``/``code``. Validation issues
carry a ``path`` and a finer-grained ``code`` so a report can say which key failed
without inventing a new top-level code.
"""

from dataclasses import dataclass, field

from site_pipeline.result import BLOCKED, EXIT_CODES, FAILED, OK, REFUSED

PLAN_HASH_MISSING = "failed.plan_hash_missing"
PLAN_HASH_REQUIRED = "blocked.plan_hash_required"
STALE_PLAN = "refused.stale_plan"
SCHEMA_INVALID = "refused.schema_invalid"
SCHEMA_CONFLICT = "refused.schema_conflict"
MISSING_APPROVED_SCHEMA = "blocked.missing_approved_schema"
MISSING_ACCESS_MODEL = "blocked.missing_access_model"

# The codes this phase must actually produce, and the only ones it may return for
# a contract/approval/lifecycle failure.
RESERVED_CODES = (
    PLAN_HASH_MISSING,
    PLAN_HASH_REQUIRED,
    STALE_PLAN,
    SCHEMA_INVALID,
    SCHEMA_CONFLICT,
    MISSING_APPROVED_SCHEMA,
    MISSING_ACCESS_MODEL,
)

# Two adjacent codes are used where the design already defines them for these
# conditions; neither is reserved and neither replaces one above.
APPROVAL_REJECTED = "blocked.approval_rejected"
MISSING_INTEGRATION = "blocked.missing_integration"
# The seven reserved codes cover schema, hashes, approvals and access. They do not
# name an illegal lifecycle step, so the phase adds exactly one code for it (with
# its test): a caller can branch on it, and an unnamed refusal is unreviewable.
LIFECYCLE_INVALID = "refused.lifecycle_invalid"


def status_of(code):
    """The result status a code belongs to; the code prefix is the status."""
    return str(code).split(".", 1)[0]


@dataclass
class ContractResult:
    """One contract/approval/lifecycle outcome.

    ``issues`` is ordered and stable: it is sorted by ``(path, code, message)`` so
    two runs over the same contract produce the same report.
    """

    status: str
    code: str
    message: str = ""
    issues: list = field(default_factory=list)
    details: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.status not in EXIT_CODES:
            raise ValueError(f"unknown result status {self.status!r}")
        if self.code.split(".", 1)[0] != self.status:
            raise ValueError(f"code {self.code!r} does not match status {self.status!r}")

    @property
    def ok(self):
        return self.status == OK

    @property
    def exit_code(self):
        return EXIT_CODES[self.status]

    def sorted_issues(self):
        return sorted(self.issues, key=lambda item: (item.get("path", ""), item.get("code", ""), item.get("message", "")))

    def to_dict(self):
        return {
            "status": self.status,
            "code": self.code,
            "message": self.message,
            "exit_code": self.exit_code,
            "issues": self.sorted_issues(),
            "details": dict(sorted(self.details.items())),
        }


def ok(message="", **details):
    return ContractResult(OK, "ok.contract", message, details=details)


def refused(code, message, issues=(), **details):
    return ContractResult(REFUSED, code, message, list(issues), details)


def blocked(code, message, issues=(), **details):
    return ContractResult(BLOCKED, code, message, list(issues), details)


def failed(code, message, issues=(), **details):
    return ContractResult(FAILED, code, message, list(issues), details)


def issue(path, code, message, severity="error"):
    """One validation finding. ``code`` is finer-grained than the result code."""
    return {"path": path, "code": code, "message": message, "severity": severity}


def api_sha256_forbidden_in_payload(contract):
    """True when a payload-declared hash would make the payload unhashable.

    ``api_sha256`` is the hash of the generated OpenAPI artefact; it is produced at
    generation time and may only live in the hashes sidecar. A payload that carries
    one is refused rather than silently ignored, because ignoring it would let a
    caller believe a hand-written value was verified.
    """
    found = []

    def walk(node, path):
        if isinstance(node, dict):
            for key, value in node.items():
                child = f"{path}.{key}" if path else str(key)
                if key == "api_sha256":
                    found.append(child)
                walk(value, child)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{path}[{index}]")

    walk(contract, "$")
    return found
