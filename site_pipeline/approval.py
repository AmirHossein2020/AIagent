"""Approval-ledger binding and canonical plan identity.

The ledger itself is owned by :mod:`site_semantics.assumptions`: an entry is only
an approval after it passes ``_validate_entry`` (explicit approval, statement,
site, provenance, capability topics, resource ownership). This module adds the
three things a *pipeline* needs on top of that:

* every approval must carry the canonical SHA-256 of the plan document it was
  written for, and that hash must equal the hash of the plan being generated --
  an approval for one reconstruction cannot authorise another, even on the same
  host;
* every approval is re-bound to this plan's site identities as a second check,
  which is the coarse gate ``site_semantics`` already understands;
* the plan has one canonical hash, computed the same way everywhere, so a schema
  or approval artifact can be proven to describe the plan that was loaded.

Nothing here sets ``explicit_approval``, widens a capability, or adds a
resource: those are the properties B1.1 was built around, and the pipeline must
not open a second path around them. A ledger that cannot prove which plan it was
written for authorises nothing -- missing, malformed and mismatched hashes are
all rejected, and nothing is migrated implicitly.
"""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from site_semantics import assumptions

PLAN_HASH_FIELD = "plan_sha256"
PLAN_HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class ApprovalBindingError(ValueError):
    """An approval file that cannot be used for this plan."""


@dataclass(frozen=True)
class PlanIdentity:
    """The identities an approval or artifact may be bound to."""

    plan_sha256: str
    plan_id: str
    reconstruction_id: str
    url: str
    origin: str

    def to_dict(self) -> dict:
        return {
            "plan_sha256": self.plan_sha256,
            "plan_id": self.plan_id,
            "reconstruction_id": self.reconstruction_id,
            "url": self.url,
            "origin": self.origin,
        }

    @property
    def run_id(self) -> str:
        """The stable id used for staging and artifact provenance."""
        return self.reconstruction_id or f"sha-{self.plan_sha256[:12]}"


def _canonical_plan_text(plan) -> str:
    """The exact bytes a plan hash is taken over.

    The whole plan document is hashed, with sorted keys and fixed separators.
    Nothing is excluded: a WebsitePlan is a static artifact produced by
    inspection and adaptation, it carries no clock, no path that varies between
    two runs of the same inspection, and no field that is irrelevant to which
    pages and facts the plan describes. A reformatted file hashes the same; a
    changed page set, title, section or source does not.
    """
    return json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def plan_sha256(plan) -> str:
    """The canonical hash of a loaded plan."""
    return hashlib.sha256(_canonical_plan_text(plan).encode("utf-8")).hexdigest()


def identity_of(plan) -> PlanIdentity:
    source = (plan or {}).get("source") or {}
    return PlanIdentity(
        plan_sha256=plan_sha256(plan),
        plan_id=str(source.get("plan_id") or ""),
        reconstruction_id=str(source.get("reconstruction_id") or ""),
        url=str(source.get("url") or ""),
        origin=str(source.get("origin") or ""),
    )


@dataclass(frozen=True)
class ApprovalFile:
    """One approval document: the validated ledger and the raw entries it came from.

    The raw entries are kept because ``Assumption`` deliberately carries no plan
    hash: the semantic layer binds an approval to a *site*, and the pipeline binds
    it to a *plan*. Keeping both here means neither layer has to know about the
    other's field.
    """

    ledger: object
    entries: tuple = ()

    def by_id(self) -> dict:
        found = {}
        for entry in self.entries or ():
            if isinstance(entry, dict):
                identifier = str(entry.get("assumption_id") or "")
                if identifier:
                    found[identifier] = entry
        return found


def read_approvals(path) -> ApprovalFile:
    """Load an approval document, failing closed on any read problem."""
    if path is None:
        return ApprovalFile(assumptions.load([]), ())
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ApprovalBindingError(f"the approval file could not be read: {error}") from error
    entries = payload.get("assumptions") if isinstance(payload, dict) else payload
    if not isinstance(entries, list):
        raise ApprovalBindingError("the approval file must contain a list of assumptions")
    return ApprovalFile(assumptions.load(entries), tuple(entries))


def load_ledger(path):
    """The validated ledger alone (kept for callers that do not bind a plan)."""
    return read_approvals(path).ledger


def bind(approval, plan):
    """Re-validate every entry against this plan and return the usable ledger.

    ``approval`` is an :class:`ApprovalFile` (the normal path) or a bare ledger,
    in which case no entry can prove its plan hash and all of them are rejected.

    Entries that fail semantic validation, that are bound to a different site, or
    that do not carry the hash of *this* plan are kept in ``ledger.rejected``
    (never silently dropped) so the gate can report
    ``blocked.approval_rejected`` and the audit artifact can show why.
    """
    identity = identity_of(plan)
    source = (plan or {}).get("source") or {}
    if isinstance(approval, ApprovalFile):
        ledger, entries = approval.ledger, approval.by_id()
    else:
        ledger, entries = approval, {}

    bound = assumptions.revalidate(ledger or assumptions.load([]), source)
    accepted = []
    rejected = list(bound.rejected)
    for item in bound.assumptions:
        recorded = (entries.get(item.assumption_id) or {}).get(PLAN_HASH_FIELD)
        if not isinstance(recorded, str) or not PLAN_HASH_PATTERN.match(recorded):
            rejected.append(
                f"{item.assumption_id}: the approval records no valid {PLAN_HASH_FIELD}; an "
                "approval must name the plan document it was written for"
            )
            continue
        if recorded != identity.plan_sha256:
            rejected.append(
                f"{item.assumption_id}: the approval is bound to plan {recorded[:12]}, but this "
                f"plan hashes to {identity.plan_sha256[:12]}; the plan changed, so the approval "
                "does not apply (review the plan and approve it again)"
            )
            continue
        accepted.append(item)
    return assumptions.AssumptionLedger(assumptions=accepted, rejected=sorted(set(rejected))), identity


def rejected(ledger) -> list:
    return sorted(set((ledger.rejected if ledger else []) or []))


__all__ = [
    "ApprovalBindingError",
    "ApprovalFile",
    "PLAN_HASH_FIELD",
    "PLAN_HASH_PATTERN",
    "PlanIdentity",
    "bind",
    "identity_of",
    "load_ledger",
    "plan_sha256",
    "read_approvals",
    "rejected",
]
