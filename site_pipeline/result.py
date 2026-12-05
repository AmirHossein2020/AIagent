"""The structured result of one reconstruction run.

A run ends in exactly one of four states, and the state is carried by a stable
code from a closed set. ``main`` returns :attr:`ReconstructionResult.exit_code`
unchanged, so the process status is a property of the result and never of a
print statement.

Every non-``ok`` state is a complete answer: it names what was and was not
generated. Nothing here writes a file.
"""

from dataclasses import dataclass, field

OK = "ok"
BLOCKED = "blocked"
REFUSED = "refused"
FAILED = "failed"

STATUSES = (OK, BLOCKED, REFUSED, FAILED)

# Exit codes are the approved contract: ok 0, usage 1, blocked 2, refused 3,
# failed 4. ``usage`` is produced by the CLI before a run exists, so it is not a
# result status.
EXIT_CODES = {OK: 0, BLOCKED: 2, REFUSED: 3, FAILED: 4}
USAGE_EXIT_CODE = 1

# The closed set of result codes. A code may only be added together with a
# test: a caller can branch on it, so an unreviewed code is an unreviewed
# contract.
CODES = frozenset(
    {
        "ok.published",
        "blocked.needs_user_input",
        "blocked.provisional_unacknowledged",
        "blocked.approval_rejected",
        "blocked.missing_approved_schema",
        "blocked.plan_hash_required",
        "blocked.missing_access_model",
        "refused.decision_invalid",
        "refused.route_architecture_mismatch",
        "refused.capability_without_resources",
        "refused.scope_mismatch",
        "refused.schema_invalid",
        "refused.schema_conflict",
        "refused.stale_plan",
        "refused.output_exists",
        "refused.output_locked",
        "refused.unknown_route",
        "refused.full_stack_not_enabled",
        "refused.lifecycle_invalid",
        "failed.inspection_or_plan",
        "failed.plan_invalid",
        "failed.analysis",
        "failed.analysis_invalid",
        "failed.decision",
        "failed.brief",
        "failed.generation",
        "failed.install",
        "failed.build",
        "failed.publication",
        "failed.verification",
        "failed.resume_without_plan",
        "failed.plan_hash_missing",
    }
)


@dataclass
class ReconstructionResult:
    """One run's outcome, its evidence and the paths it wrote."""

    status: str
    code: str
    message: str = ""
    route: str = ""
    architecture: str = ""
    decision_state: str = ""
    reconstruction_id: str = ""
    audit_dir: str = ""
    project_path: str = ""
    staging_discarded: bool = False
    details: dict = field(default_factory=dict)
    checks: dict = field(default_factory=dict)
    artifacts: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.status not in EXIT_CODES:
            raise ValueError(f"unknown result status {self.status!r}")
        if self.code not in CODES:
            raise ValueError(f"unknown result code {self.code!r}")
        if self.code.split(".", 1)[0] != self.status:
            raise ValueError(
                f"result code {self.code!r} does not belong to status {self.status!r}"
            )

    @property
    def ok(self) -> bool:
        return self.status == OK

    @property
    def exit_code(self) -> int:
        return EXIT_CODES[self.status]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "code": self.code,
            "ok": self.ok,
            "exit_code": self.exit_code,
            "message": self.message,
            "route": self.route,
            "architecture": self.architecture,
            "decision_state": self.decision_state,
            "reconstruction_id": self.reconstruction_id,
            "audit_dir": self.audit_dir,
            "project_path": self.project_path,
            "staging_discarded": self.staging_discarded,
            "details": self.details,
            "checks": self.checks,
            "artifacts": self.artifacts,
        }

    def console_lines(self) -> list:
        """The human summary, printed by ``main`` after the run has finished."""
        lines = [f"Reconstruction: {self.status.upper()} ({self.code})"]
        if self.message:
            lines.append(self.message)
        if self.architecture or self.decision_state:
            lines.append(
                f"Decision: architecture {self.architecture or 'unknown'}, "
                f"state {self.decision_state or 'unknown'}"
                + (f", route {self.route}" if self.route else ", no route")
            )
        for label, key in (
            ("Build", "build"),
            ("Browser verification", "verification"),
        ):
            check = (self.checks or {}).get(key)
            if isinstance(check, dict) and check:
                state = "passed" if check.get("ok") else "failed"
                lines.append(f"{label}: {state}" + (f" ({check.get('detail', '')})" if check.get("detail") else ""))
        if self.project_path:
            lines.append(f"Output: {self.project_path}")
        else:
            lines.append("Project output: none published")
        if self.audit_dir:
            lines.append(f"Audit artifacts: {self.audit_dir}")
        if not self.ok:
            # The historical CLI line, kept so existing callers and tests that
            # read the console still see and reject an incomplete run.
            lines.append("Project generation did NOT complete successfully.")
        return lines
