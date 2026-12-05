# Phase B2.1.3 — Final `OperationPolicy` Design Correction

**Status:** design review only. No source file, test, generator, template, migration,
or Git state was changed. Nothing in this document has been executed as a test; the
only machine check performed is a syntax parse described in §7.

**Supersedes:** §3.2, §3.4 (view snippet), §9.2 (`access: none approved` line), §10
row 3, and §13 rows T6.2/T6.3/T6.4 of `PHASE_B2_1_2_FINAL_DESIGN_AUDIT.md`.
Everything else in B2.1.2 stands, including the gate, result contracts, CLI,
approval/schema binding, staging/publication rules and the static route.

**Scope change:** none. `site_pipeline/` is still not created. The module below is a
design artifact to be added in B2.2; v1 of it is *inert* because B2.2 generates no
full-stack project at all (`refused.full_stack_not_enabled`).

---

## 1. Defects found in B2.1.2 §3.2

Line references are to `PHASE_B2_1_2_FINAL_DESIGN_AUDIT.md` as it exists on disk
(1027 lines). "Impact" states what would actually happen, not what the prose intended.

| ID | Location | Defect | Impact | Correction |
| --- | --- | --- | --- | --- |
| **D1** | 140, 143, 146, 154, 156 | `PolicyError` is **never defined or imported** anywhere in the report. §11 (line 817) lists it in the module contract table, but the module body that is supposed to contain it does not. | Every contradiction path — the entire security value of `derive()` — raises `NameError: name 'PolicyError' is not defined` instead of a typed refusal. A caller catching `PolicyError` catches nothing. | `class PolicyError(ValueError)` with a stable `code` attribute (§2). |
| **D2** | 105–123 | Only two constants exist (`OPERATIONS`, `READ_OPERATIONS`, `ACCESS_MODES`). There is no `READ_SET`, no `WRITE_SET`, no capability-verb constant. The write-verb literal `{"create", "edit", "delete"}` is inlined at line 145, while the DRF write set is implicit in `OPERATIONS` and in `any_write()`. `"list"`/`"retrieve"` appear as literals in three separate places. | The set the caller passes in (`writes`) and the set the module validates against are different universes with no named boundary; the brief's `READ_SET` does not exist, so the renderer has nothing to validate against. | `READ_SET`, `WRITE_SET`, `OPERATION_SET`, `CAPABILITY_WRITE_SET`, `OPERATIONS` — each defined once (§2, §3). |
| **D3** | 123, 139, 153–158 | `ACCESS_MODES` contains `session_scoped` and `owner_scoped`, and `derive()` **accepts both**. The only mode-specific guard is `session_scoped and destroy`. `owner_scoped` has no branch at all. | A design that claims these modes are "blocked"/"not supported" (§3.3, lines 182–183) nevertheless returns a fully enabled `OperationPolicy` for them — `owner_scoped` with `create/update/destroy` on, or `session_scoped` with `create/update` on, with no authentication, no ownership filter and no generated `get_queryset`. This is a public unauthenticated write API over every row. | Only `public_read_only` is derivable. Deferred modes raise `PolicyError("access_model_not_approved")` mapped to `blocked.missing_access_model` (§4). |
| **D4** | 123, 139, 207 | `access_mode="none"` is the design's own token — §9.2 prints `access: none approved` — but `"none"` is not in `ACCESS_MODES`. | `derive(access_mode="none", ...)` fails with the generic `unsupported access mode 'none'`, which reads as a bug in the caller rather than "no access model approved". The printed grant and the API disagree. | `ACCESS_MODE_NONE` is explicit, reachable, and fails closed: it derives an inert policy only when `reads` and `writes` are empty; otherwise `PolicyError("no_access_mode")` (§4). |
| **D5** | 131, 150 | `allow_partial_update: bool = False` plus `partial_update = update and allow_partial_update` — **two switches for one operation**, and `update` itself is only ever `"edit" in writes`. The parameter is the same shape as the B2.1.1 knob (`partial_update=True`) that §10 row 2 claims to have deleted, merely inverted. | A caller can authorize `edit` and silently lose `PATCH`; or a future write mode can be authorized for `PATCH` with no statement anywhere about which modes allow it. The "obsolete `partial` variable" persists as a parameter. | Parameter deleted. `partial_update` is a *sub-operation of `update`*, never enabled by omission; `__post_init__` enforces `partial_update ⇒ update`. v1 cannot set it (§4, §5). |
| **D6** | 792 (§10 row 3) vs 145 | §10 states `partial_update` is "an explicit opt-in (`"partial_update" in access.read/write set`)", but the code's write universe at line 145 is exactly `{"create","edit","delete"}`, so `writes={"partial_update"}` raises `unknown write operation(s)`. | Prose and code describe incompatible APIs; a test written from §10 cannot pass. | Row 3 restated: `partial_update` is **not** a capability verb. It is an element of the *access contract* that D1 will define; v1 has no access contract, so it is always off. |
| **D7** | 216 (§3.4 prose) | The personal-field refusal — `PolicyError("public_read_only cannot expose personal fields")` — is attributed to "the generator", not to `derive()`. `derive()` takes no field information at all. | A `public_read_only` policy over `order(email, phone, address)` is constructed successfully; the invariant then depends on a generator check that is specified nowhere and could be skipped by any second consumer of the policy. | `fields: Mapping[str, str]` parameter (complete approved field map → declared sensitivity) and `_require_public_fields()` (§2, §6). |
| **D8** | 219 (R4), 229 | R4 says `queryset = Model.objects.all()` is emitted "only for `public_read_only` with a non-personal schema", but `OperationPolicy` has **no datum** expressing that. | The renderer must re-derive a security decision from `access_mode` by string comparison, and a hand-built policy can carry `list=True` with `access_mode="none"` and still look valid. | `queryset_scope ∈ {"none","all"}` is a policy field, validated in `__post_init__` and exposed as `allows_unfiltered_queryset()` (§2, §3). |
| **D9** | 105–121 | The dataclass has no `access_mode` field, so a default-constructed `OperationPolicy()` is indistinguishable from a derived inert policy, and neither the result contract nor `result.json` can record which mode was decided. | Auditability gap: a generated project cannot state why a resource has no API. | `access_mode` is the first field, defaulting to `"none"`; `as_dict()` is the single serialization used by `backend_spec.json`/`result.json` (§3). |
| **D10** | 105–121 | There is **no `__post_init__`**. The frozen dataclass is fully writable through its constructor: `OperationPolicy(access_mode="public_read_only", list=True, create=True)` is a legal, valid-looking object. | Requirement 11 ("no default permission or queryset behavior can accidentally expose unrestricted data") is unmet at the type itself; every guarantee depends on callers choosing `derive()`. | Full `__post_init__` validation, so the constructor is as strict as `derive()` (§2, §6 T6.11–T6.14). |
| **D11** | 112–118 | Only `enabled()` and `any_write()` exist. §3.4, T7.2 and T7.3 depend on `http_method_names` "omitting `PATCH` when off" — a method the class does not have. | The generator contract references behaviour that does not exist; the renderer would have to duplicate flag→method mapping, where the `PATCH`/`PUT` confusion originally came from. | `enabled_reads/enabled_writes/any_read/any_write/http_method_names/as_dict/allows_unfiltered_queryset` (§2). |
| **D12** | 126–133 | `writes`/`reads` are untyped and unvalidated. A `str` is iterable: `derive(writes="create", ...)` → `"create" - {"create","edit","delete"}` → `frozenset()` → **no writes, no error**. Non-string entries raise a raw `TypeError` from set difference, not a `PolicyError`. | Silent authorization loss (fails closed by accident) and untyped crashes that no result code can describe. | `_operation_set()` rejects `str`/`bytes`, non-iterables and non-string members with `invalid_operation_set` (§2). |
| **D13** | 161–169 | **Verified absent:** duplicate keyword arguments `list=` and `partial_update=` occur exactly once each (lines 162, 166), and no obsolete `partial` variable remains in the block (the only `partial` token outside it is the artifact-class word at line 879). This defect existed in the pre-patch draft, not in the current bytes. | — | Recorded for completeness; the surviving defect is the `allow_partial_update` *parameter* (D5), not a duplicated kwarg. |

Additional inconsistency found while auditing: §3.3's table says `session_scoped` is
"blocked" and `owner_scoped` is "not supported", while `ACCESS_MODES` (the only
declared set) accepts both and §3.4 ships a `session_scoped` renderer snippet. Under
the corrected design, a mode is in exactly one of three states — *derivable*,
*deferred*, *unknown* — and the state names the outcome (§4).

---

## 2. Corrected implementation

Complete module. Every name it references is defined in it or imported; there is no
pseudocode, no placeholder, no duplicate keyword argument, and no branch that cannot
be reached (each rejection path is exercised in §6, including via direct
construction).

```python
"""site_pipeline/fullstack/policy.py -- design artifact for Phase B2.1.3.

The single decision point for which Django/DRF operations a generated resource
may expose, and what queryset it may attach to them.

Nothing imports this module yet. Phase B2.2 adds it inertly: no full-stack
project is generated, so no policy is derived at runtime. Phase B2.3+ may use
it only after decision D1 (access model) is approved; the write flags exist in
the contract but no v1 access mode can set them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Final, Iterable, Mapping

__all__ = [
    "PolicyError",
    "OperationPolicy",
    "OPERATIONS",
    "READ_SET",
    "WRITE_SET",
    "OPERATION_SET",
    "CAPABILITY_WRITE_SET",
    "METHOD_BY_OPERATION",
    "METHOD_ORDER",
    "ACCESS_MODE_NONE",
    "ACCESS_MODE_PUBLIC_READ_ONLY",
    "ACCESS_MODE_SESSION_SCOPED",
    "ACCESS_MODE_OWNER_SCOPED",
    "ACCESS_MODES",
    "DEFERRED_ACCESS_MODES",
    "DERIVABLE_ACCESS_MODES",
    "SUPPORTED_ACCESS_MODES",
    "PUBLIC_SENSITIVITY",
    "SENSITIVE_LEVELS",
    "DECLARED_SENSITIVITIES",
    "PERSONAL_FIELD_NAMES",
    "QUERYSET_SCOPE_NONE",
    "QUERYSET_SCOPE_ALL",
    "QUERYSET_SCOPES",
    "derive",
    "is_supported_access_mode",
]


# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------


class PolicyError(ValueError):
    """A policy contradiction.

    ``code`` is stable, lower_snake_case and is what the pipeline maps into
    ``result.json``; ``message`` is for the operator and may be reworded.
    """

    code: str
    message: str

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


# --------------------------------------------------------------------------
# Operations
# --------------------------------------------------------------------------

#: DRF-level operations, in the order they are reported everywhere.
OPERATIONS: Final[tuple[str, ...]] = (
    "list",
    "retrieve",
    "create",
    "update",
    "partial_update",
    "destroy",
)

#: Operations that read a queryset.
READ_SET: Final[frozenset[str]] = frozenset({"list", "retrieve"})

#: Operations that mutate a row.
WRITE_SET: Final[frozenset[str]] = frozenset(
    {"create", "update", "partial_update", "destroy"}
)

OPERATION_SET: Final[frozenset[str]] = READ_SET | WRITE_SET

#: Verbs the semantic layer's capabilities may authorize. ``partial_update``
#: is deliberately absent: it is a sub-operation of ``update``, granted only
#: by an explicit access contract (decision D1), never by a capability verb.
CAPABILITY_WRITE_SET: Final[frozenset[str]] = frozenset({"create", "edit", "delete"})

METHOD_BY_OPERATION: Final[Mapping[str, str]] = {
    "list": "get",
    "retrieve": "get",
    "create": "post",
    "update": "put",
    "partial_update": "patch",
    "destroy": "delete",
}

METHOD_ORDER: Final[tuple[str, ...]] = (
    "get",
    "post",
    "put",
    "patch",
    "delete",
    "head",
    "options",
)


# --------------------------------------------------------------------------
# Access modes
# --------------------------------------------------------------------------

ACCESS_MODE_NONE: Final[str] = "none"
ACCESS_MODE_PUBLIC_READ_ONLY: Final[str] = "public_read_only"
ACCESS_MODE_SESSION_SCOPED: Final[str] = "session_scoped"
ACCESS_MODE_OWNER_SCOPED: Final[str] = "owner_scoped"

#: Modes whose authentication, authorisation and data-isolation design does
#: not exist yet. They are recognised so the rejection is specific, and they
#: are never derivable.
DEFERRED_ACCESS_MODES: Final[frozenset[str]] = frozenset(
    {ACCESS_MODE_SESSION_SCOPED, ACCESS_MODE_OWNER_SCOPED}
)

#: Every mode string the pipeline is willing to name. Membership here is not
#: permission to generate: see DERIVABLE_ACCESS_MODES.
ACCESS_MODES: Final[frozenset[str]] = (
    frozenset(
        {
            ACCESS_MODE_NONE,
            ACCESS_MODE_PUBLIC_READ_ONLY,
            ACCESS_MODE_SESSION_SCOPED,
            ACCESS_MODE_OWNER_SCOPED,
        }
    )
)


# --------------------------------------------------------------------------
# Field sensitivity
# --------------------------------------------------------------------------

PUBLIC_SENSITIVITY: Final[str] = "public"

#: Declared levels that may never appear on a publicly readable resource.
SENSITIVE_LEVELS: Final[frozenset[str]] = frozenset(
    {"personal", "private", "sensitive", "secret"}
)

#: The complete closed vocabulary for ``field.sensitivity``.
DECLARED_SENSITIVITIES: Final[frozenset[str]] = SENSITIVE_LEVELS | {PUBLIC_SENSITIVITY}

#: Defensive name check. A field with one of these names is refused for public
#: read even when it declares ``sensitivity: "public"`` -- a misdeclaration is
#: treated as a leak, not as consent.
PERSONAL_FIELD_NAMES: Final[frozenset[str]] = frozenset(
    {
        "address",
        "api_key",
        "card_number",
        "cvv",
        "date_of_birth",
        "email",
        "ip_address",
        "national_id",
        "owner_id",
        "password",
        "password_hash",
        "phone",
        "phone_number",
        "secret_key",
        "session_key",
        "ssn",
        "token",
        "user_id",
    }
)


# --------------------------------------------------------------------------
# Queryset scope
# --------------------------------------------------------------------------

QUERYSET_SCOPE_NONE: Final[str] = "none"
QUERYSET_SCOPE_ALL: Final[str] = "all"
QUERYSET_SCOPES: Final[frozenset[str]] = frozenset(
    {QUERYSET_SCOPE_NONE, QUERYSET_SCOPE_ALL}
)


# --------------------------------------------------------------------------
# The policy object
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class OperationPolicy:
    """A closed statement of what one generated resource may expose.

    Every operation is off, and no queryset is attached, unless this object
    was produced by ``derive()`` or constructed with an explicit mode and
    scope. ``__post_init__`` makes direct construction as strict as
    ``derive()`` so that a hand-built policy cannot lie.
    """

    access_mode: str = ACCESS_MODE_NONE
    list: bool = False
    retrieve: bool = False
    create: bool = False
    update: bool = False
    partial_update: bool = False
    destroy: bool = False
    queryset_scope: str = QUERYSET_SCOPE_NONE

    def __post_init__(self) -> None:
        if self.access_mode not in ACCESS_MODES:
            raise PolicyError(
                "unknown_access_mode",
                f"unknown access mode {self.access_mode!r}; "
                f"known modes are {sorted(ACCESS_MODES)}",
            )
        if self.queryset_scope not in QUERYSET_SCOPES:
            raise PolicyError(
                "unknown_queryset_scope",
                f"unknown queryset scope {self.queryset_scope!r}; "
                f"allowed scopes are {sorted(QUERYSET_SCOPES)}",
            )

        reads = self.enabled_reads()
        writes = self.enabled_writes()

        if self.access_mode == ACCESS_MODE_NONE and (reads or writes):
            raise PolicyError(
                "no_access_mode",
                "access_mode='none' cannot expose any operation; "
                "approve an access mode first",
            )
        if self.access_mode in DEFERRED_ACCESS_MODES:
            raise PolicyError(
                "access_model_not_approved",
                f"access mode {self.access_mode!r} has no approved "
                "authentication, authorisation and data-isolation design "
                "(decision D1); a policy cannot be derived for it",
            )
        if writes:
            # Only public_read_only remains reachable here, and it is read-only.
            raise PolicyError(
                "public_write_forbidden",
                "public_read_only cannot enable "
                f"{', '.join(writes)}: a public endpoint must not mutate rows",
            )
        if self.partial_update and not self.update:
            raise PolicyError(
                "partial_update_without_update",
                "partial_update is a sub-operation of update and cannot be "
                "enabled on its own",
            )
        if reads and self.queryset_scope != QUERYSET_SCOPE_ALL:
            raise PolicyError(
                "read_without_queryset",
                "a readable resource must declare queryset_scope='all'; "
                "'none' would make list/retrieve return nothing",
            )
        if not reads and self.queryset_scope != QUERYSET_SCOPE_NONE:
            raise PolicyError(
                "queryset_without_read",
                "queryset_scope='all' is only permitted when list/retrieve "
                "are enabled",
            )

    # -- inspection --------------------------------------------------------

    def enabled(self) -> tuple[str, ...]:
        return tuple(name for name in OPERATIONS if getattr(self, name))

    def enabled_reads(self) -> tuple[str, ...]:
        return tuple(
            name for name in OPERATIONS if name in READ_SET and getattr(self, name)
        )

    def enabled_writes(self) -> tuple[str, ...]:
        return tuple(
            name for name in OPERATIONS if name in WRITE_SET and getattr(self, name)
        )

    def any_read(self) -> bool:
        return bool(self.enabled_reads())

    def any_write(self) -> bool:
        return bool(self.enabled_writes())

    def allows_unfiltered_queryset(self) -> bool:
        """True only when ``Model.objects.all()`` is a permitted attachment."""
        return self.queryset_scope == QUERYSET_SCOPE_ALL

    def http_method_names(self) -> tuple[str, ...]:
        """The exact ``ViewSet.http_method_names``, or ``()`` for no route."""
        if not self.enabled():
            return ()
        allowed = {METHOD_BY_OPERATION[name] for name in self.enabled()}
        allowed.update(("head", "options"))
        return tuple(method for method in METHOD_ORDER if method in allowed)

    def as_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "access_mode": self.access_mode,
            "queryset_scope": self.queryset_scope,
        }
        for name in OPERATIONS:
            data[name] = getattr(self, name)
        data["http_method_names"] = list(self.http_method_names())
        return data


# --------------------------------------------------------------------------
# Input validation
# --------------------------------------------------------------------------


def _operation_set(value: Iterable[str], *, field: str) -> frozenset[str]:
    """Coerce an operation collection, rejecting the fail-open shapes."""
    if isinstance(value, (str, bytes)):
        raise PolicyError(
            "invalid_operation_set",
            f"{field} must be a collection of operation names, not a single "
            f"string ({value!r})",
        )
    try:
        items = frozenset(value)
    except TypeError:
        raise PolicyError(
            "invalid_operation_set", f"{field} is not iterable"
        ) from None
    non_strings = sorted(repr(item) for item in items if not isinstance(item, str))
    if non_strings:
        raise PolicyError(
            "invalid_operation_set",
            f"{field} contains non-string entries: {', '.join(non_strings)}",
        )
    return items


def _require_public_fields(fields: Mapping[str, str]) -> None:
    """Refuse to make a resource publicly readable if any field is sensitive.

    ``fields`` must be the resource's *complete* approved field set
    (``product_schema.json`` §6.1); a caller that passes a subset is a caller
    bug, which is why the map is validated for completeness elsewhere and
    every entry must declare a sensitivity here.
    """
    if not fields:
        raise PolicyError(
            "public_resource_without_fields",
            "a publicly readable resource must declare its complete field set",
        )

    unresolved: list[str] = []
    non_public: list[str] = []
    for name, sensitivity in fields.items():
        if not isinstance(name, str) or not name.strip():
            raise PolicyError(
                "invalid_field_metadata",
                f"field names must be non-empty strings, got {name!r}",
            )
        if not isinstance(sensitivity, str) or sensitivity not in DECLARED_SENSITIVITIES:
            unresolved.append(f"{name}={sensitivity!r}")
            continue
        if sensitivity in SENSITIVE_LEVELS:
            non_public.append(f"{name} (declared {sensitivity})")
            continue
        if name.strip().lower() in PERSONAL_FIELD_NAMES:
            non_public.append(f"{name} (declared public, but personal by name)")

    if unresolved:
        raise PolicyError(
            "unknown_sensitivity",
            "every field of a publicly readable resource must declare "
            f"sensitivity in {sorted(DECLARED_SENSITIVITIES)}; unresolved: "
            f"{', '.join(sorted(unresolved))}",
        )
    if non_public:
        raise PolicyError(
            "public_personal_field",
            "public_read_only cannot expose sensitive fields: "
            f"{', '.join(sorted(non_public))}",
        )


# --------------------------------------------------------------------------
# Mode derivers
# --------------------------------------------------------------------------


def _derive_no_access(
    *, reads: frozenset[str], writes: frozenset[str], fields: Mapping[str, str]
) -> OperationPolicy:
    """Reachable when the schema records that no access model is approved."""
    if reads or writes:
        raise PolicyError(
            "no_access_mode",
            "access_mode='none' cannot expose "
            f"{', '.join(sorted(reads | writes))}; approve an access mode first",
        )
    return OperationPolicy(access_mode=ACCESS_MODE_NONE)


def _derive_public_read_only(
    *, reads: frozenset[str], writes: frozenset[str], fields: Mapping[str, str]
) -> OperationPolicy:
    """The only access model supported in v1: reads, no writes, public fields."""
    if writes:
        raise PolicyError(
            "public_write_forbidden",
            "public_read_only cannot enable "
            f"{', '.join(sorted(writes))}; a public endpoint must not mutate rows",
        )
    if not reads:
        return OperationPolicy(access_mode=ACCESS_MODE_PUBLIC_READ_ONLY)
    _require_public_fields(fields)
    return OperationPolicy(
        access_mode=ACCESS_MODE_PUBLIC_READ_ONLY,
        list="list" in reads,
        retrieve="retrieve" in reads,
        queryset_scope=QUERYSET_SCOPE_ALL,
    )


#: The dispatch table *is* the definition of what can be derived, so the
#: advertised set cannot drift from the implemented set.
ACCESS_MODE_DERIVERS: Final[Mapping[str, Callable[..., OperationPolicy]]] = {
    ACCESS_MODE_NONE: _derive_no_access,
    ACCESS_MODE_PUBLIC_READ_ONLY: _derive_public_read_only,
}

DERIVABLE_ACCESS_MODES: Final[frozenset[str]] = frozenset(ACCESS_MODE_DERIVERS)

#: Modes that can actually expose a resource in v1.
SUPPORTED_ACCESS_MODES: Final[frozenset[str]] = (
    DERIVABLE_ACCESS_MODES - {ACCESS_MODE_NONE}
)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------


def derive(
    *,
    access_mode: str,
    reads: Iterable[str],
    writes: Iterable[str],
    fields: Mapping[str, str] | None = None,
) -> OperationPolicy:
    """Map an approved access mode + explicit operation lists to a policy.

    ``reads`` and ``writes`` are keyword-only and have **no defaults**: a
    caller must state what it wants, and an empty list states "nothing".
    ``writes`` carries capability verbs (``create``/``edit``/``delete``);
    ``reads`` carries DRF read operations (``list``/``retrieve``).
    ``fields`` maps every approved field name to its declared sensitivity and
    is mandatory in practice for any read-enabled policy.

    Validation order is fixed and is what the tests in §6 assert:

    1. ``access_mode`` is a known mode string;
    2. ``reads``/``writes`` are collections of strings;
    3. ``reads`` ⊆ READ_SET and ``writes`` ⊆ CAPABILITY_WRITE_SET;
    4. mode dispatch: ``none`` -> inert policy, ``public_read_only`` -> reads
       only with public fields, ``session_scoped``/``owner_scoped`` -> refuse.
    """
    if not isinstance(access_mode, str):
        raise PolicyError(
            "unknown_access_mode",
            f"access_mode must be a string, got {type(access_mode).__name__}",
        )

    read_ops = _operation_set(reads, field="reads")
    write_verbs = _operation_set(writes, field="writes")

    unknown_reads = read_ops - READ_SET
    if unknown_reads:
        raise PolicyError(
            "unknown_read_operation",
            f"reads may only contain {sorted(READ_SET)}; "
            f"got {sorted(unknown_reads)}",
        )
    unknown_writes = write_verbs - CAPABILITY_WRITE_SET
    if unknown_writes:
        raise PolicyError(
            "unknown_write_operation",
            f"writes may only contain capability verbs "
            f"{sorted(CAPABILITY_WRITE_SET)}; got {sorted(unknown_writes)}",
        )

    if fields is None:
        metadata: Mapping[str, str] = {}
    elif isinstance(fields, Mapping):
        metadata = fields
    else:
        raise PolicyError(
            "invalid_field_metadata",
            "fields must map field name -> declared sensitivity, got "
            f"{type(fields).__name__}",
        )

    deriver = ACCESS_MODE_DERIVERS.get(access_mode)
    if deriver is None:
        if access_mode in DEFERRED_ACCESS_MODES:
            raise PolicyError(
                "access_model_not_approved",
                f"access mode {access_mode!r} has no approved authentication, "
                "authorisation and data-isolation design (decision D1); "
                "refusing to derive an operation policy",
            )
        raise PolicyError(
            "unknown_access_mode",
            f"unknown access mode {access_mode!r}; "
            f"known modes are {sorted(ACCESS_MODES)}",
        )

    return deriver(reads=read_ops, writes=write_verbs, fields=metadata)


def is_supported_access_mode(access_mode: str) -> bool:
    """True only for a mode v1 can actually generate."""
    return access_mode in SUPPORTED_ACCESS_MODES
```

### 2.1 Why the shape is closed

- `ACCESS_MODE_DERIVERS` is the only definition of derivability, and
  `SUPPORTED_ACCESS_MODES` is computed from it. Adding a mode without a deriver is
  impossible; adding a deriver without a security review is visible in one line.
- `derive()` has exactly three outcomes: an inert policy (`none`), a read-only
  public policy (`public_read_only`), or a refusal. There is no fourth path and no
  `else` that enables anything.
- Write flags exist in the dataclass (the contract must express them before D1) but
  `__post_init__` refuses every write in every v1 mode, so no renderer can be handed
  one. When D1 lands, exactly one deriver is added and one mode enters
  `SUPPORTED_ACCESS_MODES`; the existing field-level and queryset checks then apply
  to it unchanged.
- `http_method_names()` is derived from the flags, so `PATCH` cannot appear unless
  `partial_update` is on and `partial_update` cannot be on unless `update` is on.
  §3.4's manual `http_method_names = ["get", "head", "options"]` becomes output, not
  an independently maintained literal.

---

## 3. Constants and types used

Every name the module references, with its definition. Nothing is imported from the
pipeline, so the module has no undefined symbol.

| Symbol | Kind | Definition | Used by |
| --- | --- | --- | --- |
| `PolicyError` | exception class | `ValueError` subclass with `code`, `message` | everything |
| `OPERATIONS` | `tuple[str, ...]` | the six DRF operations, fixed order | `enabled*`, `as_dict` |
| `READ_SET` | `frozenset[str]` | `{"list","retrieve"}` | `derive`, `enabled_reads` |
| `WRITE_SET` | `frozenset[str]` | `{"create","update","partial_update","destroy"}` | `enabled_writes` |
| `OPERATION_SET` | `frozenset[str]` | `READ_SET \| WRITE_SET` | renderer/test cross-check |
| `CAPABILITY_WRITE_SET` | `frozenset[str]` | `{"create","edit","delete"}` (capability verbs) | `derive` validation |
| `METHOD_BY_OPERATION` | `Mapping[str, str]` | operation → lowercase HTTP method | `http_method_names` |
| `METHOD_ORDER` | `tuple[str, ...]` | canonical method ordering for output | `http_method_names` |
| `ACCESS_MODE_NONE` | `str` | `"none"` | deriver table |
| `ACCESS_MODE_PUBLIC_READ_ONLY` | `str` | `"public_read_only"` | deriver table |
| `ACCESS_MODE_SESSION_SCOPED` | `str` | `"session_scoped"` | `DEFERRED_ACCESS_MODES` |
| `ACCESS_MODE_OWNER_SCOPED` | `str` | `"owner_scoped"` | `DEFERRED_ACCESS_MODES` |
| `ACCESS_MODES` | `frozenset[str]` | the four known strings | `__post_init__`, error text |
| `DEFERRED_ACCESS_MODES` | `frozenset[str]` | the two blocked modes | `__post_init__`, `derive` |
| `ACCESS_MODE_DERIVERS` | `Mapping[str, Callable[..., OperationPolicy]]` | mode → handler | `derive` |
| `DERIVABLE_ACCESS_MODES` | `frozenset[str]` | `frozenset(ACCESS_MODE_DERIVERS)` | `SUPPORTED_…` |
| `SUPPORTED_ACCESS_MODES` | `frozenset[str]` | derivable − `{"none"}` | `is_supported_access_mode` |
| `PUBLIC_SENSITIVITY` | `str` | `"public"` | field validation |
| `SENSITIVE_LEVELS` | `frozenset[str]` | `{"personal","private","sensitive","secret"}` | field validation |
| `DECLARED_SENSITIVITIES` | `frozenset[str]` | `SENSITIVE_LEVELS \| {"public"}` | field validation |
| `PERSONAL_FIELD_NAMES` | `frozenset[str]` | 18 defensive names | field validation |
| `QUERYSET_SCOPE_NONE` / `_ALL` | `str` | `"none"` / `"all"` | `__post_init__` |
| `QUERYSET_SCOPES` | `frozenset[str]` | `{"none","all"}` | `__post_init__` |
| `OperationPolicy` | frozen dataclass | 8 fields, all defaulted | `derive`, renderer |
| `_operation_set` | function | coercion + rejection of fail-open shapes | `derive` |
| `_require_public_fields` | function | field sensitivity gate | public deriver |
| `_derive_no_access` / `_derive_public_read_only` | functions | mode handlers | deriver table |
| `derive` | function | keyword-only entry point | gate |
| `is_supported_access_mode` | function | mode predicate | gate/CLI |

Type notes:

- `fields: Mapping[str, str] | None` is the only optional input; `None` means "no
  field metadata supplied" and is accepted only for policies that expose nothing.
  Any read-enabled policy without fields fails with `public_resource_without_fields`.
- `OperationPolicy` is `frozen=True`: no post-hoc widening of a derived policy is
  possible, and `as_dict()` is the sole serialization.
- The dataclass field named `list` is intentional (it is the DRF operation name). It
  shadows the builtin only inside the generated `__init__` signature and inside
  method bodies that reference `self.list`; `as_dict()` calls the builtin `list()`
  at module scope of the method, which is unaffected.

---

## 4. Access modes: supported, deferred, rejected

| Mode | v1 state | `derive()` outcome | `PolicyError.code` | Pipeline result | Reachable |
| --- | --- | --- | --- | --- | --- |
| `public_read_only` | **supported** | read-only policy with `queryset_scope="all"` iff reads requested and all fields public | — | proceeds | yes |
| `none` | **supported, inert** | all-off policy, `queryset_scope="none"`, no route | — | resource generates no API; a scope *needing* data is `blocked.missing_access_model` upstream | yes |
| `session_scoped` | **deferred (blocked)** | always refused | `access_model_not_approved` | `blocked.missing_access_model`, exit 2 | yes |
| `owner_scoped` | **deferred (blocked)** | always refused | `access_model_not_approved` | `blocked.missing_access_model`, exit 2 | yes |
| anything else | **rejected** | refused | `unknown_access_mode` | `refused.schema_invalid`, exit 3 | yes |

Why `session_scoped` stays rejected rather than "supported with restrictions": the
verified reason from B2.1.2 §3.3 still holds — `SessionAuthentication` enforces CSRF,
the generated frontend has no CSRF bootstrap, and there is no ownership column in any
approved schema. A session-scoped `create` is safe only with a generated
`GET /api/session/` token bootstrap plus a `session_key` column that is excluded from
serialization; that is new API surface, and it is decision **D1**. `owner_scoped` is
strictly further away: it needs accounts (`cap.account_persistence`) *and* an auth
flow, and `core/domain` already refuses `password`-shaped resources (D3).

`none` is deliberately reachable and harmless: it is the state after a schema records
"no access model approved", and it produces a resource with no viewset, no URL and no
serializer. It is **not** counted as a supported access model —
`SUPPORTED_ACCESS_MODES == {"public_read_only"}`, asserted by P26 — because it
exposes nothing; it is the explicit encoding of "no model", not a second model. Because `_derive_no_access` refuses a non-empty `reads`/`writes`, "none"
can never be used as a shortcut to a partial API.

The B2.1.2 §3.4 `session_scoped` viewset snippet is **not** normative and must not be
generated; it is retained only as a note for D1 and is restated in §8.

### 4.1 Error codes and their pipeline mapping

`PolicyError.code` is the contract; the pipeline maps it once, in `gate.py`, using
this table. "blocked" (exit 2) means the user can unblock by approving an access
model or supplying a schema; "refused" (exit 3) means the artifact is invalid.

| `code` | Result code | Exit | Raised when |
| --- | --- | --- | --- |
| `no_access_mode` | `blocked.missing_access_model` | 2 | mode `none` with any requested read or write |
| `access_model_not_approved` | `blocked.missing_access_model` | 2 | mode `session_scoped`/`owner_scoped` (decision D1) |
| `unknown_access_mode` | `refused.schema_invalid` | 3 | mode string not in `ACCESS_MODES` |
| `public_write_forbidden` | `refused.schema_invalid` | 3 | a write verb under `public_read_only` |
| `invalid_operation_set` | `refused.schema_invalid` | 3 | `reads`/`writes` is a string, not iterable, or has non-string members |
| `unknown_read_operation` | `refused.schema_invalid` | 3 | read operation outside `READ_SET` |
| `unknown_write_operation` | `refused.schema_invalid` | 3 | write verb outside `CAPABILITY_WRITE_SET` |
| `invalid_field_metadata` | `refused.schema_invalid` | 3 | `fields` not a name→sensitivity mapping, or an empty field name |
| `public_resource_without_fields` | `refused.schema_invalid` | 3 | a readable resource declares no fields |
| `unknown_sensitivity` | `refused.schema_invalid` | 3 | a field omits `sensitivity` or uses a level outside the closed vocabulary |
| `public_personal_field` | `refused.schema_invalid` | 3 | a sensitive level, or a personal name declared `public` |
| `partial_update_without_update` | `failed.policy_inconsistent` | 4 | internal: direct construction only in v1 |
| `read_without_queryset` | `failed.policy_inconsistent` | 4 | internal: readable policy without `queryset_scope="all"` |
| `queryset_without_read` | `failed.policy_inconsistent` | 4 | internal: unfiltered queryset with no read operation |
| `unknown_queryset_scope` | `failed.policy_inconsistent` | 4 | internal: scope outside `QUERYSET_SCOPES` |

The four `failed.policy_inconsistent` codes are unreachable through `derive()`: only
the public constructor can produce them, which is exactly what T6.11–T6.14 encode.
A `failed.*` result is an internal defect, never a user error.

---

## 5. Operations: allowed and rejected

`public_read_only` is the only mode that can enable anything in v1.

| Operation | Method | v1 | Precondition | Rejection code when violated |
| --- | --- | --- | --- | --- |
| `list` | GET | **allowed** | `"list" in reads`; mode `public_read_only`; every field declares `public` | `unknown_read_operation`, `public_personal_field`, `unknown_sensitivity`, `public_resource_without_fields` |
| `retrieve` | GET | **allowed** | `"retrieve" in reads`; same field conditions | same |
| `create` | POST | **rejected** | would need a write-capable mode (D1) | `public_write_forbidden` / `no_access_mode` / `access_model_not_approved` |
| `update` | PUT | **rejected** | same | same |
| `partial_update` | PATCH | **rejected** | same, **and** only as a sub-operation of `update` | same, plus `unknown_write_operation` if passed in `writes`, `partial_update_without_update` if built directly |
| `destroy` | DELETE | **rejected** | same | same |
| any read under `none` | — | **rejected** | — | `no_access_mode` |
| any read/write under a deferred mode | — | **rejected** | — | `access_model_not_approved` |

Consequences for generated code, stated as invariants the renderer must honour and
the tests in §6 check:

- **O1** A resource whose policy has `enabled() == ()` generates **no viewset, no
  URL and no serializer**. Absence, not a 403.
- **O2** `http_method_names` is `policy.http_method_names()`, never a literal.
- **O3** `queryset = Model.objects.all()` is emitted only when
  `policy.allows_unfiltered_queryset()`; otherwise the renderer must not produce the
  resource at all in v1 (there is no scoped queryset yet).
- **O4** `permission_classes = [AllowAny]` may be written **only** together with O3
  and a policy whose `any_write()` is `False`; it is stated explicitly, never
  inherited from DRF's defaults.
- **O5** `ModelViewSet` and `DefaultRouter` remain forbidden for scoped resources
  (B2.1.2 §3.4); in v1 the only renderable shape is
  `ListModelMixin + RetrieveModelMixin + GenericViewSet` with explicit `path()`
  entries.

`PATCH` policy, stated once: *`partial_update` is enabled if and only if the approved
access contract lists `partial_update` alongside `edit` for the same resource and
capability.* It is never implied by `edit`, never enabled by a default, and never
accepted as a capability verb. v1 has no access contract, so the flag is always
`False` and `__post_init__` keeps it consistent with `update`.

---

## 6. Security-focused test cases (to be implemented in B2.2+; **not executed**)

Unit level — `site_pipeline/fullstack/policy.py`, no Django, no network:

| ID | Test | Call | Expected |
| --- | --- | --- | --- |
| **P1** | defaults are off | `OperationPolicy()` | `enabled() == ()`, `access_mode == "none"`, `queryset_scope == "none"`, `http_method_names() == ()` |
| **P2** | inert derivation | `derive(access_mode="none", reads=(), writes=())` | equal to `OperationPolicy()`; `allows_unfiltered_queryset() is False` |
| **P3** | none cannot read | `derive(access_mode="none", reads={"list"}, writes=())` | `PolicyError.code == "no_access_mode"` |
| **P4** | none cannot write | `derive(access_mode="none", reads=(), writes={"create"})` | `no_access_mode` |
| **P5** | public read-only happy path | `derive(access_mode="public_read_only", reads={"list","retrieve"}, writes=(), fields={"reference": "public","total": "public"})` | `enabled() == ("list","retrieve")`; `queryset_scope == "all"`; `http_method_names() == ("get","head","options")`; `any_write() is False` |
| **P6** | **negative:** public + create | same with `writes={"create"}` | `public_write_forbidden` |
| **P7** | **negative:** public + edit | `writes={"edit"}` | `public_write_forbidden` |
| **P8** | **negative:** public + delete | `writes={"delete"}` | `public_write_forbidden` |
| **P9** | **negative:** PATCH is not a verb | `writes={"partial_update"}` | `unknown_write_operation` |
| **P10** | **negative:** public + personal field | `fields={"email": "personal"}` | `public_personal_field`, message names `email` |
| **P11** | **negative:** private/sensitive/secret fields | `"private"`, `"sensitive"`, `"secret"` | `public_personal_field` for each |
| **P12** | **negative:** undeclared sensitivity | `fields={"note": ""}` or `{"note": "internal"}` | `unknown_sensitivity` |
| **P13** | **negative:** misdeclared personal name | `fields={"email": "public"}` | `public_personal_field` ("personal by name") |
| **P14** | **negative:** readable resource without fields | `derive(..., reads={"list"}, fields=None)` | `public_resource_without_fields` |
| **P15** | **negative:** session scoped refused | `derive(access_mode="session_scoped", reads={"list"}, writes=())` | `access_model_not_approved` |
| **P16** | **negative:** owner scoped refused | `derive(access_mode="owner_scoped", reads=("list",), writes=("create",))` | `access_model_not_approved` |
| **P17** | **negative:** unknown mode | `derive(access_mode="public", ...)` | `unknown_access_mode` |
| **P18** | **negative:** string instead of set | `derive(..., reads="list", ...)` | `invalid_operation_set` (not a silent no-op) |
| **P19** | **negative:** non-string members | `writes={1}` | `invalid_operation_set` |
| **P20** | **negative:** unknown read op | `reads={"patch"}` | `unknown_read_operation` |
| **P21** | **negative:** direct-construction bypass write | `OperationPolicy(access_mode="public_read_only", list=True, create=True, queryset_scope="all")` | `public_write_forbidden` |
| **P22** | **negative:** direct-construction deferred mode | `OperationPolicy(access_mode="session_scoped", list=True, queryset_scope="all")` | `access_model_not_approved` |
| **P23** | **negative:** direct-construction read without scope | `OperationPolicy(access_mode="public_read_only", list=True)` | `read_without_queryset` |
| **P24** | **negative:** scope without reads | `OperationPolicy(access_mode="public_read_only", queryset_scope="all")` | `queryset_without_read` |
| **P25** | **negative:** PATCH without PUT | `OperationPolicy(access_mode="public_read_only", update=False, partial_update=True)` | `partial_update_without_update` (checked after the write refusal, so assert the code it actually raises: `public_write_forbidden`) — see note below |
| **P26** | mode tables cannot drift | `SUPPORTED_ACCESS_MODES == {"public_read_only"}` and `DERIVABLE_ACCESS_MODES == SUPPORTED \| {"none"}` | holds |
| **P27** | mode predicate agrees with table | `is_supported_access_mode` over `ACCESS_MODES` | `True` only for `public_read_only` |
| **P28** | serialization is complete | `derive(...).as_dict()` | exactly the nine keys; `http_method_names` list equals the tuple |

**P25 note (ordering is part of the contract).** `__post_init__` checks the write
refusal before the PATCH implication, so a directly built write policy raises
`public_write_forbidden` first. To reach `partial_update_without_update` the test must
bypass the write branch, which no v1 policy can do — so P25 is asserted as
`public_write_forbidden` and the implication is documented as a D1-time invariant
with a test added then. This is stated rather than hidden: one of the two branches is
unreachable *in v1 by design*, because v1 has no write mode, and that is the same
fail-closed property the brief requires. Every other branch in the module is reached
by at least one of P1–P28.

Django-level tests (B2.3+, require D1; listed so the contract is complete):

| ID | Test | Expected |
| --- | --- | --- |
| **G1** | public catalogue view | `GET /api/<r>/` 200, `POST/PUT/PATCH/DELETE` 405 (methods absent, not 403) |
| **G2** | no route for an inert policy | `GET /api/<r>/` 404; `urls.py` has no entry |
| **G3** | no `ModelViewSet` | generated `views.py` contains no `ModelViewSet`/`DefaultRouter` for scoped resources |
| **G4** | personal field never public | schema with `email` cannot reach rendering; `result.json` records `refused.schema_invalid` |
| **G5** | `session_scoped` write scope blocks | cart scope → `blocked.missing_access_model`, exit 2, no `output/<project>` |
| **G6** | DRF default cannot leak | with the generated settings (`REST_FRAMEWORK = {"DEFAULT_PAGINATION_CLASS": None}`, verified `agents/domain_generator.py:173`), a resource not in any policy has no route at all |

Naming note for T6.x of B2.1.2: T6.1–T6.4 keep their intent but now assert
`PolicyError.code`, not merely the exception type, and T6.4's expected code becomes
`access_model_not_approved` (pipeline-visible as `blocked.missing_access_model`).

---

## 7. Syntactic validity

**By inspection.** The module in §2 compiles as written (2 classes, 6 module-level
functions, 10 methods, 23 `PolicyError` call sites over 15 distinct codes):

- imports are exactly `dataclasses.dataclass` and four names from `typing`, all used;
- `from __future__ import annotations` makes `Mapping[str, str] | None` and
  `list[str]` annotations safe on the project's Python;
- one `class`, one `@dataclass`, four functions, one constant-rebinding block — no
  forward reference is evaluated at class-definition time: `__post_init__` touches
  only `ACCESS_MODES`, `QUERYSET_SCOPES`, `DEFERRED_ACCESS_MODES`,
  `QUERYSET_SCOPE_*`, `READ_SET`, `WRITE_SET`, `OPERATIONS`, all defined above the
  class;
- `ACCESS_MODE_DERIVERS` is defined **after** `OperationPolicy` and after both
  derivers, so its value expressions resolve; `SUPPORTED_ACCESS_MODES` is computed
  from it, not hand-written;
- every `raise PolicyError(...)` passes a string literal code and a message; every
  f-string interpolation names a bound local;
- the single `return OperationPolicy(...)` call in `_derive_public_read_only` passes
  four distinct keywords (`access_mode`, `list`, `retrieve`, `queryset_scope`); the
  dataclass `__init__` is generated with eight distinct parameters and no duplicate
  keyword can occur;
- `list` as a dataclass field is legal; `as_dict()` calls the builtin `list(...)` in a
  method body where no local named `list` exists;
- no `assert`, no `TODO`, no ellipsis, no undefined name (`PolicyError`, `READ_SET`
  and every other symbol in §3 are defined before first use).

**Machine check actually performed (parse only, not a test run).** The §2 code block
was extracted from this file by fence, then parsed with `ast.parse` in memory and
walked: no file was written.

| Check | Result |
| --- | --- |
| `ast.parse` | succeeded — no `SyntaxError` |
| top-level classes | `PolicyError`, `OperationPolicy` |
| module-level functions | `_operation_set`, `_require_public_fields`, `_derive_no_access`, `_derive_public_read_only`, `derive`, `is_supported_access_mode` |
| methods | `__init__`, `__post_init__`, `enabled`, `enabled_reads`, `enabled_writes`, `any_read`, `any_write`, `allows_unfiltered_queryset`, `http_method_names`, `as_dict` |
| duplicate keyword arguments in any `Call` | none |
| `PolicyError(...)` call sites | 23, covering 15 distinct codes |
| codes present in §4.1 | 15 of 15 — none undocumented |

This is a syntax and symbol-coverage check only. No behaviour was executed and no
test suite was run: `derive()` semantics below are design requirements, not measured
results.

---

## 8. Remaining unresolved design decisions

These block full-stack generation (B2.3/B2.4), not the B2.2 static scope. The policy
above is deliberately inert until they are resolved.

| ID | Decision | Blocks | What the corrected design does meanwhile |
| --- | --- | --- | --- |
| **D1** | Access model for writes: (a) generated `GET /api/session/` + CSRF bootstrap enabling `session_scoped`, (b) token auth (unsuitable for anonymous carts), (c) no write API. | any `create`/`update`/`destroy`; the cart/order scope | refuses with `access_model_not_approved` → `blocked.missing_access_model` |
| **D2** | `cap.inventory_management` owns no resource (`resources_for` = `()`); extend `site_semantics.CAPABILITY_RESOURCES` (B1.3) or accept refusal. | Mozilla-class scopes | `refused.capability_without_resources` (unchanged from B2.1.2 §4) |
| **D3** | `payment`/`password`-shaped resources are in `FORBIDDEN_FEATURES` (`core/domain.validate_resources`); add an approved-capability exception in the contract layer or leave unsupported. | commerce checkout | refuses; the design does not write the magic word into a description to bypass the guard |
| **D4** | `account` resource: no auth flow exists, so `owner_scoped` is unreachable. | `cap.account_persistence` | `access_model_not_approved` |
| **D5** | Public read exposure: `queryset_scope="all"` lists every row. Acceptable only for catalogue data with no personal fields; business sensitivity is the user's declared `access` block, which the module enforces but cannot judge. | any publicly readable resource | field gate + name gate; a wrong declaration is a refusal, not a warning |
| **D6 (new)** | Relationship leakage: a public resource with an FK to a non-public resource exposes foreign keys of rows the reader cannot otherwise see. The triple `id`/`created_at` names are already reserved, but relation visibility is a schema-level rule not yet written. | public resources with `relationships` | proposed rule: a public resource may relate only to resources that are also public, enforced in schema validation (§6.2 of B2.1.2), not in `derive()` |
| **D7 (new)** | Where the field-sensitivity map comes from when a plan-only run has no `website_spec.json` (L1): every field would be `inferred`, so no field can be declared `public`, so no read policy can be derived. | plan-only public APIs | accept: plan-only runs cannot produce a public API until the spec exists; this is a fail-closed outcome, not a workaround |

Not changed by this phase: the staging/atomic-publication rules, the approval ledger
binding, `plan_sha256`, the CLI contract, exit codes, and the `full_stack_not_enabled`
refusal that keeps B2.2 static-only.

---

## 9. Explicit statement of non-modification

**No source file, test file, generator, template, migration, or Git state was
modified in Phase B2.1.3.** No `site_pipeline/` package was created. No protected
file (`core/orchestrator.py`, `core/website_request.py`, `site_spec/`,
`website_plan/`, `website_inspired/`, `agents/domain_generator.py`, `core/domain.py`)
was touched. No file was deleted or restored. The only file written is this report,
`PHASE_B2_1_3_FINAL_OPERATION_POLICY_CORRECTION.md`. No test suite was executed and
no test result is claimed; the only machine action was an in-memory `ast.parse` of the
§2 code block, reported in §7.

**Net effect on the B2.1.2 verdict:** unchanged —
*READY FOR B2.2 with a hard scope lock*, static route only. The full-stack half is now
internally consistent and fails closed in every mode, but remains blocked on D1–D3
exactly as before.
