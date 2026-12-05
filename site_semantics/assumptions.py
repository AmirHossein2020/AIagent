"""Product assumptions: the only way an unobserved requirement may be built.

An assumption is a *product decision by the owner*, not an inference. It carries
a stable id, the exact sentence that was approved, the site it is bound to, the
capabilities it permits, who approved it and when. The rules enforced here are:

* nothing is approved implicitly -- an entry without ``approved_by``,
  ``approved_at``, ``site`` and ``explicit_approval: true`` is rejected outright;
* approval is scoped -- ``permitted_capabilities`` is an allow-list, and a
  capability that is not on it stays unauthorised even when a sibling capability
  from the same assumption is approved;
* approval is bound to one site -- ``site`` must match the analysed plan's
  origin, URL, plan id or reconstruction id, so an approval cannot be replayed
  against a different reference;
* the approval must be *about* what it grants -- every permitted capability must
  be mentioned by one of its topic words in the statement or the scope, so a
  sentence about a cart cannot authorise payments, shipping or accounts;
* resources are not a source of authority -- ``permitted_resources`` may only
  narrow the resources the permitted capabilities already own
  (:data:`signals.CAPABILITY_RESOURCES`), never add a table of its own.

Expiry is **not** supported. ``approved_at`` is a provenance timestamp and is only
checked for being a valid ISO-8601 date-time; there is no implicit expiry window,
and none is invented here. A stale approval must be withdrawn or replaced by the
owner (the decision lists it as a reversal condition). This limitation is
deliberate: guessing at a validity period would silently revoke approvals.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime

from site_semantics import signals as catalogue

LEDGER_VERSION = "1.0"

REQUIRED_FIELDS = (
    "assumption_id",
    "statement",
    "scope",
    "site",
    "approved_by",
    "approved_at",
    "permitted_capabilities",
    "explicit_approval",
)


class AssumptionError(ValueError):
    """An assumption that cannot authorise anything."""


def _parse_time(value):
    text = str(value or "").strip()
    if not text:
        raise AssumptionError("an approved assumption needs an approval timestamp")
    candidate = text.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(candidate)
    except ValueError as error:
        raise AssumptionError(f"approval timestamp {text!r} is not an ISO-8601 date-time") from error


def normalise_site(value):
    """The comparable identity of a site: host when a URL, the value otherwise."""
    text = str(value or "").strip().lower()
    if not text:
        return ""
    if "//" in text:
        text = text.split("//", 1)[1]
    return text.split("/")[0].strip()


def source_identities(source):
    """Every identity a plan's ``source`` exposes, normalised for comparison."""
    source = source or {}
    found = set()
    for key in ("origin", "url", "final_url", "plan_id", "reconstruction_id"):
        value = normalise_site(source.get(key))
        if value:
            found.add(value)
    return found


@dataclass
class Assumption:
    """One owner-approved product requirement."""

    assumption_id: str
    statement: str
    scope: str
    approved_by: str
    approved_at: str
    permitted_capabilities: tuple
    permitted_resources: tuple = ()
    explicit_approval: bool = False
    site: str = ""

    def permits(self, capability):
        return capability in self.permitted_capabilities

    def binds(self, source):
        """Whether this approval names the reference described by ``source``.

        An assumption with no identity, or one that matches nothing the plan
        reports, binds nothing: the check fails closed.
        """
        identity = normalise_site(self.site)
        if not identity:
            return False
        return identity in source_identities(source)

    def to_dict(self):
        return {
            "assumption_id": self.assumption_id,
            "statement": self.statement,
            "scope": self.scope,
            "site": self.site,
            "approved_by": self.approved_by,
            "approved_at": self.approved_at,
            "permitted_capabilities": list(self.permitted_capabilities),
            "permitted_resources": list(self.permitted_resources),
            "explicit_approval": self.explicit_approval,
        }


@dataclass
class AssumptionLedger:
    """The approved assumptions available to one analysis run."""

    assumptions: list = field(default_factory=list)
    rejected: list = field(default_factory=list)

    def get(self, assumption_id):
        for assumption in self.assumptions:
            if assumption.assumption_id == assumption_id:
                return assumption
        return None

    def approving(self, capability):
        """Every approved assumption that permits ``capability``.

        Only ledger members count; membership is decided by :func:`load` (and by
        :func:`revalidate`), so an object built by hand is not an approval until
        it passes :func:`_validate_entry`.
        """
        return [
            item
            for item in self.assumptions
            if item.explicit_approval is True and item.permits(capability)
        ]

    def approved_capabilities(self):
        found = {}
        for assumption in self.assumptions:
            if assumption.explicit_approval is not True:
                continue
            for capability in assumption.permitted_capabilities:
                found.setdefault(capability, assumption.assumption_id)
        return found

    def to_dict(self):
        return {
            "ledger_version": LEDGER_VERSION,
            "assumptions": [item.to_dict() for item in self.assumptions],
            "rejected": list(self.rejected),
        }


def _validate_entry(entry, position):
    if not isinstance(entry, dict):
        raise AssumptionError(f"assumption {position} is not an object")
    missing = [name for name in REQUIRED_FIELDS if name not in entry]
    if missing:
        raise AssumptionError(
            f"assumption {entry.get('assumption_id') or position} is missing {', '.join(missing)}"
        )
    identifier = str(entry.get("assumption_id") or "").strip()
    if not identifier:
        raise AssumptionError(f"assumption {position} has no id")
    statement = str(entry.get("statement") or "").strip()
    if len(statement) < 12:
        raise AssumptionError(f"{identifier}: the statement must be the exact approved sentence")
    if str(entry.get("scope") or "").strip() == "":
        raise AssumptionError(f"{identifier}: the scope must be stated")
    site = str(entry.get("site") or "").strip()
    if not site:
        raise AssumptionError(f"{identifier}: the approval must name the site it is bound to")
    if str(entry.get("approved_by") or "").strip() == "":
        raise AssumptionError(f"{identifier}: approval provenance is missing")
    _parse_time(entry.get("approved_at"))
    if entry.get("explicit_approval") is not True:
        raise AssumptionError(f"{identifier}: explicit approval was not recorded")

    permitted = entry.get("permitted_capabilities")
    if not isinstance(permitted, list) or not permitted:
        raise AssumptionError(f"{identifier}: no permitted capability is named")
    unknown = sorted(item for item in permitted if item not in catalogue.CAPABILITY_KIND)
    if unknown:
        raise AssumptionError(f"{identifier}: unknown capability {', '.join(unknown)}")

    # What was approved in words must cover what is being granted. A capability
    # whose topic is absent from the statement and the scope is refused, which is
    # what stops "approve a cart" from also approving payments.
    stated = f"{statement} {str(entry.get('scope') or '')}".lower()
    for capability in sorted(permitted):
        topics = catalogue.CAPABILITY_TOPICS.get(capability) or ()
        if not topics or not any(word.lower() in stated for word in topics):
            raise AssumptionError(
                f"{identifier}: the statement and scope do not mention {capability!r}"
            )

    resources = entry.get("permitted_resources") or []
    if not isinstance(resources, list):
        raise AssumptionError(f"{identifier}: permitted_resources must be a list")
    resources = [str(item) for item in resources]
    owned = set()
    for capability in permitted:
        owned.update(catalogue.resources_for(capability))
    extra = sorted(set(resources) - owned)
    if extra:
        raise AssumptionError(
            f"{identifier}: resource(s) {', '.join(extra)} are not owned by the permitted capabilities"
        )

    return Assumption(
        assumption_id=identifier,
        statement=statement,
        scope=str(entry["scope"]).strip(),
        approved_by=str(entry["approved_by"]).strip(),
        approved_at=str(entry["approved_at"]).strip(),
        permitted_capabilities=tuple(permitted),
        permitted_resources=tuple(resources),
        explicit_approval=True,
        site=site,
    )


def load(entries):
    """Build a ledger, rejecting (never approving) malformed entries."""
    ledger = AssumptionLedger()
    seen = set()
    for position, entry in enumerate(entries or []):
        try:
            assumption = _validate_entry(entry, position)
        except AssumptionError as error:
            ledger.rejected.append(str(error))
            continue
        if assumption.assumption_id in seen:
            ledger.rejected.append(f"{assumption.assumption_id}: duplicate assumption id")
            continue
        seen.add(assumption.assumption_id)
        ledger.assumptions.append(assumption)
    ledger.assumptions.sort(key=lambda item: item.assumption_id)
    return ledger


def revalidate(ledger, source):
    """Re-derive a ledger from its own entries, keeping only usable approvals.

    A caller may hand ``analyze`` a ledger it built by hand, so each entry is
    re-read through :func:`_validate_entry` and then bound to the plan's site. An
    entry that fails either step authorises nothing and is recorded as rejected.
    """
    ledger = ledger or AssumptionLedger()
    entries = [item.to_dict() if isinstance(item, Assumption) else item for item in ledger.assumptions]
    reloaded = load(entries)
    accepted = []
    rejected = list(ledger.rejected) + list(reloaded.rejected)
    for assumption in reloaded.assumptions:
        if assumption.binds(source):
            accepted.append(assumption)
        else:
            rejected.append(
                f"{assumption.assumption_id}: the approval is bound to {assumption.site!r}, "
                "which is not this reference"
            )
    return AssumptionLedger(assumptions=accepted, rejected=sorted(set(rejected)))


def load_file(path):
    with open(path, encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, dict):
        return load(payload.get("assumptions") or [])
    return load(payload)


def to_json(ledger):
    return json.dumps(ledger.to_dict(), indent=2, ensure_ascii=False, sort_keys=False) + "\n"
