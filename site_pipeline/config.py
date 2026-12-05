"""The immutable configuration of one reconstruction run."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReconstructionConfig:
    """Everything a run needs, with no implicit defaults read from the clock.

    ``output_dir`` is the *audit* directory (``f23_audit/<slug>``). The generated
    project is staged under ``output_root/.staging`` and published atomically to
    ``output_root/<project>``; the two roots are deliberately separate so an
    audit artifact can never be mistaken for a published project.

    ``plan_path`` skips inspection entirely and loads a recorded plan from disk.
    That is the offline fixture path and the ``--resume`` mechanism: an approval
    is bound to the canonical SHA-256 of one plan document, so a re-inspection
    that changes the plan invalidates it and requires a fresh approval.
    """

    output_dir: Path
    plan_path: Path | None = None
    max_pages: int = 8
    max_depth: int = 1
    inspection_timeout: float = 180.0
    approvals_path: Path | None = None
    allow_demo: bool = False
    resume: bool = False
    interactive_approval: bool = False
    verify: bool = True
    build: bool = True
    output_root: str = "output"

    @classmethod
    def from_options(cls, options, output_dir):
        """Build a config from parsed CLI options and the audit directory."""
        return cls(
            output_dir=Path(output_dir),
            plan_path=getattr(options, "plan", None),
            approvals_path=getattr(options, "approvals", None),
            allow_demo=bool(getattr(options, "demo", False)),
            resume=bool(getattr(options, "resume", False)),
            interactive_approval=bool(getattr(options, "interactive_approval", False)),
            verify=bool(getattr(options, "verify", True)),
        )
