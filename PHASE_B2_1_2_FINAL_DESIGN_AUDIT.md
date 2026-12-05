# Phase B2.1.2 — Final Design Audit

**Audits:** `PHASE_B2_1_1_INTEGRATION_DESIGN_REVISED.md` (B2.1.1).
**Status:** DESIGN ONLY. No source file was created, modified, generated or executed
for this phase. Every claim below is either **VERIFIED** against a file that was read
(line ranges listed in §1) or **UNVERIFIED** and marked as such. No test was run and
none is claimed to pass.

---

## 1. Source inspected for this audit

Read in full or in the exact ranges given. Line numbers are from the working tree.

| File | Range | Used to verify |
| --- | --- | --- |
| `main.py` | 1–21 (whole file) | argv joining, return value, `sys.exit` |
| `core/website_request.py` | 36–100 | `WebsiteRequest` fields, `domain` property, `parse_website_request` matching rules |
| `core/orchestrator.py` | 269–409, 411–441 | `build_website`, `build_project`, URL branch |
| `core/domain.py` | 28–60, 120–234, 296–330, 374–412 | `FORBIDDEN_FEATURES`, `ResourceSpec`/`DomainContract`, `validate_resources`, `contract_from_plan` |
| `core/project_workspace.py` | 1–30 | `ProjectWorkspace(name, base)` |
| `core/smoke.py` | 214–303, 360–377, 1090–1141 | contract extraction, multi-resource dispatch, `run()` |
| `agents/domain_generator.py` | 96–190, 250–339, 365–392, 470–600 | settings, serializers, views, urls, tests renderers |
| `agents/validator.py` | 372–390 | `validate(project_root, targets, resource, contract)` |
| `site_spec/builder.py` | 795–810 | `_reconstruction_id` formula |
| `website_plan/adapter.py` | 103–177, 295–330, 538–546 | resource derivation, per-field mapping, `_plan_id` |
| `website_plan/planner.py` | 124–214, 215–266 | `to_generation_plan`, `pipeline_readiness` |
| `website_inspired/generate.py` | 49–106, 177–221, 351–406 | `generate_project` writes workspace immediately; `load_plan` |
| `website_plan/generate.py` | 323–345 | `install_dependencies(project, work_root=None)` |
| `site_semantics/assumptions.py` | 36–48, 86–175, 245–290 | `Assumption` dataclass + `to_dict`, `load`, `revalidate`, `load_file` |
| `site_semantics/architecture.py` | 25–32, 47–262, 264–302, 304–317 | decision fields, gate, `expected_resources` |
| `site_semantics/validator.py` | 600–697 | scope ownership checks |
| `site_inspection/limits.py` | 1–70 | `InspectionLimits.address_policy` |
| `site_inspection/urls.py` | 80–100, 240–262 | `AddressPolicy(allow_loopback=False)` default |
| `site_inspection/runner.py` | 53–66 | `started_at`, policy wiring |

Read-only execution: `site_semantics.analyze/decide` over the five repository plans
(no network, no writes). Results quoted in §2.

---

## 2. Verified facts

### 2.1 Corrections to the audit brief itself

| Brief claim | Reality | Status |
| --- | --- | --- |
| "Correct `request.domain` usage if that property does not exist." | `WebsiteRequest.domain` **exists**: `core/website_request.py:45-47`, returns `urlsplit(self.url).netloc.lower()`. | **VERIFIED — no correction needed.** |
| "Missing `Path` import" | B2.1.1's `main.py` snippet used `Path(...)` without importing it. | **VERIFIED DEFECT** → §5. |
| "Missing `Command.help` contract" | B2.1.1's `Command` initially omitted `help` while `main()` read it; patched in the document body but the announcement still referenced it. | **VERIFIED DEFECT** → §5, final dataclass in §9.2. |
| "`--no-verify` inconsistency" | B2.1.1 defines `Options.verify` and uses `--no-verify` in the baseline procedure, but never declares the flag. | **VERIFIED DEFECT** → §5. |
| "Exact legacy generic-planner behavior" | `main.py:13` joins all argv; `build_project` → `parse_website_request` → `None` → `manager.plan_project` (model). A URL followed by ` --demo` (space, no `,;`/newline) fails `URL_WITH_INSTRUCTIONS`, so **today it silently reaches the LLM planner**. | **VERIFIED** → §5.4. |

### 2.2 Facts the design depends on

| Fact | Evidence |
| --- | --- |
| Static route fixtures decide as designed | **[probe]** `f22_audit/python.org/plan/website_plan.json` → `frontend_only/decided/static_reconstruction`; `f23_audit/blog.python.org/website_plan.json` → same. |
| Commerce fixtures block | **[probe]** `books.toscrape.com`, `dukadoll.com` → `frontend_only/needs_user_input/""`, `executable=False`. |
| Mozilla decides full-stack with an unowned resource | **[probe]** `full_stack/decided`, `required=[cap.inventory_management]`, `scope=["website"]`, `plan.resources == []`. |
| `cap.inventory_management` owns no resource | **[probe]** `resources_for("cap.inventory_management") == ()`. |
| Cart capabilities own exactly two resources | **[probe]** `resources_for` for both cart caps = `("order","order_line")`. |
| The B2.1.1 approval payload is accepted | **[probe]** `load()` → `rejected == []`; `decide()` → `full_stack/decided`, writes `[order.create, order_line.create]`. |
| Ledger JSON shape | `Assumption.to_dict()` emits exactly `assumption_id, statement, scope, site, approved_by, approved_at, permitted_capabilities, permitted_resources, explicit_approval`; `load_file` accepts `{"assumptions": [...]}` or a bare list. |
| Unknown ledger keys are ignored | `_validate_entry` checks `REQUIRED_FIELDS` presence only (`assumptions.py:170-181`). **No `schema` can ride in an approval.** |
| Decision validator permits entity-derived scope resources | `expected_resources(required, writable)` adds write-entity names, so `website` passes `scope.resource_unauthorised` (`validator.py:643-662`). Capability ownership is **not** separately checked. |
| Generated API is unrestricted by default | `agents/domain_generator.py:173`: `REST_FRAMEWORK = {"DEFAULT_PAGINATION_CLASS": None}` → DRF defaults: `AllowAny`, `SessionAuthentication`. |
| Generated views are full CRUD | `_views_source` → `viewsets.ModelViewSet`; `_urls_source` → `DefaultRouter`; `_tests_source` DELETE. |
| `payment` resource is contract-blocked without the word in the description | `core/domain.py:306`: `if name in FORBIDDEN_FEATURES and name not in request.lower(): _fail(...)`; `contract_from_plan` passes `plan["description"]`. `account` is **not** in `FORBIDDEN_FEATURES`. |
| `ProjectValidatorAgent.validate` signature | `agents/validator.py:372`: `validate(project_root, targets=("backend","frontend"), resource=None, contract=None)`. |
| Smoke supports multi-resource | `core/smoke.py:1090-1096` dispatches to `_run_domain` when `plan["resources"]`; `load_project_contracts` reads every `api/<path>/` pair. `_run_domain` body itself: **UNVERIFIED** (not read). |
| Generated project is created immediately | `website_inspired.generate:194`: `ProjectWorkspace(name, base=output_root)` writes files before any check. Staging is mandatory for atomicity. |
| Loopback inspection is denied by default | `site_inspection/urls.py:88` `allow_loopback=False`; wired through `InspectionLimits.address_policy` (`limits.py:64`). |
| `reconstruction_id` / `plan_id` formulas | `site_spec/builder.py:800-806` (includes `started_at`); `website_plan/adapter.py:538-546` (hashes `reconstruction_id`). Both change on re-inspection. |

---

## 3. Correction 1 — Read/API security

### 3.1 The defect in B2.1.1

B2.1.1 declared `def drf_operations(allowed_writes, *, reads=True, partial_update=True)`
— reads default **on**. Combined with `ModelViewSet`-equivalent rendering and a
`queryset = Order.objects.all()`, the generated `/api/orders/` would be a public,
unauthenticated, cross-user listing of every order. Nothing in the semantic layer
authorises that: `cap.persistent_cart` authorises *storage*, not *public disclosure*.

Two verified facts make this worse than a default-flag bug:

1. The generated `settings.py` sets no DRF authentication or permission classes, so
   DRF's `AllowAny` applies (`agents/domain_generator.py:173`).
2. `qs = Model.objects.all()` is exactly what `_views_source` emits today.

### 3.2 Independent operation policy (no defaults)

```python
# site_pipeline/fullstack/policy.py
from __future__ import annotations
from dataclasses import dataclass

OPERATIONS = ("list", "retrieve", "create", "update", "partial_update", "destroy")


@dataclass(frozen=True)
class OperationPolicy:
    """Every operation is off unless something explicitly turns it on."""

    list: bool = False
    retrieve: bool = False
    create: bool = False
    update: bool = False
    partial_update: bool = False
    destroy: bool = False

    def enabled(self) -> tuple[str, ...]:
        return tuple(name for name in OPERATIONS if getattr(self, name))

    def any_write(self) -> bool:
        return any((self.create, self.update, self.partial_update, self.destroy))


READ_OPERATIONS = frozenset({"list", "retrieve"})
ACCESS_MODES = frozenset({"public_read_only", "session_scoped", "owner_scoped"})


def derive(
    writes: frozenset[str],
    *,
    access_mode: str,
    reads: frozenset[str],
    allow_partial_update: bool = False,
) -> OperationPolicy:
    """Map capability writes + an explicit access mode into six flags.

    ``reads`` must be stated by the approved schema; there is no default.
    ``access_mode == "public_read_only"`` plus any write is a contradiction and
    raises, so a public endpoint can never be created with mutation enabled.
    """
    if access_mode not in ACCESS_MODES:
        raise PolicyError(f"unsupported access mode {access_mode!r}")
    unknown_reads = reads - READ_OPERATIONS
    if unknown_reads:
        raise PolicyError(f"unknown read operation(s) {sorted(unknown_reads)}")
    unknown_writes = writes - {"create", "edit", "delete"}
    if unknown_writes:
        raise PolicyError(f"unknown write operation(s) {sorted(unknown_writes)}")

    create = "create" in writes
    update = "edit" in writes
    partial_update = update and allow_partial_update
    destroy = "delete" in writes

    if access_mode == "public_read_only" and (create or update or destroy):
        raise PolicyError("a public_read_only resource cannot be written")
    if access_mode == "session_scoped" and destroy:
        raise PolicyError(
            "session_scoped resources may not be destroyed: an anonymous session "
            "cannot prove ownership of a prior record"
        )

    return OperationPolicy(
        list="list" in reads,
        retrieve="retrieve" in reads,
        create=create,
        update=update,
        partial_update=partial_update,
        destroy=destroy,
    )
```

The point is the invariant, stated once:

> **No operation is enabled by omission.** `list`/`retrieve` require an explicit
> `access.read` value; `create`/`update`/`partial_update`/`destroy` require the
> capability write **and** an access mode that supports writes.

### 3.3 Access modes — and the honest v1 limit

| Mode | Who may read | Who may write | Needs | v1 status |
| --- | --- | --- | --- | --- |
| `public_read_only` | anyone | nobody | nothing beyond `list`/`retrieve` | **supported** |
| `session_scoped` | same Django session only | same session only | session cookie + CSRF bootstrap | **blocked — see below** |
| `owner_scoped` | authenticated owner | authenticated owner | user accounts (`cap.account_persistence`) + auth flow | **not supported** |

**Why `session_scoped` is blocked in v1 (verified reasoning).** A session-scoped
write API needs `request.session.session_key` to exist and unsafe requests to pass
CSRF. DRF's `SessionAuthentication` enforces CSRF, and the generated frontend has no
CSRF bootstrap. Supporting it therefore requires either (a) a generated
`GET /api/session/` endpoint that creates a session and returns the CSRF token, or
(b) a custom header scheme. Both are new API surface with their own security review.
Until that is explicitly approved:

- an order/cart scope (`cap.persistent_cart`, `cap.order_creation`) whose approved
  schema requests write operations is **blocked**, not generated, with code
  `reconstruction.blocked.missing_access_model` and an explanation naming the two
  supported options;
- a cart scope may be generated **only** as `public_read_only` **and** with no writes,
  which is useless for a cart — so in practice it blocks.

This is a deliberate fail-closed outcome: no public unrestricted `/api/orders/`.

### 3.4 Enforcement in the generated code (when a mode is supported)

`public_read_only` (the only v1 mode) generates:

```python
class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Order.objects.all()          # safe: no writes, no personal data by approval
    serializer_class = OrderSerializer
    http_method_names = ["get", "head", "options"]
    permission_classes = [AllowAny]         # stated, not inherited from a global default
```

and the generator **refuses** to emit this view if the approved schema declares any
personal field (`email`, `phone`, `address`, `password`, `token`, `session_key`,
`owner_id`) — `PolicyError("public_read_only cannot expose personal fields")`. That
is a name **and** provenance check: such a field must be `approved` with
`access.sensitivity == "personal"` and then cannot be public.

`session_scoped`/`owner_scoped` renderers exist only after the access model is
approved (D1); their contract is specified but not implementable now:

```python
# session_scoped, for reference only — blocked until D1
class OrderViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                   mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticatedOrSession]
    def get_queryset(self):
        key = self.request.session.session_key or ""
        return Order.objects.filter(session_key=key) if key else Order.objects.none()
    def perform_create(self, serializer):
        serializer.save(session_key=self.request.session.session_key)
```

Serializer for that mode must exclude `session_key`; the scoped generator therefore
renders its own serializer (the parent's would expose it) — a further reason the
parent renderer is not reused for access-controlled resources.

### 3.5 Security invariants (read/API)

- **R1** No operation is enabled by default; `reads=True` does not exist.
- **R2** `public_read_only` forbids every write operation and every personal field.
- **R3** A scope that needs writes and has no approved access mode is blocked.
- **R4** `queryset = Model.objects.all()` is emitted only for `public_read_only` with
  a non-personal schema.
- **R5** Anonymous or authenticated ownership filtering is never "assumed"; it is a
  declared mode with generated `get_queryset`/`perform_create`.
- **R6** Unauthorised requests are answered by the framework's 401/403/404, and the
  generated tests assert them (not merely that the happy path works).

---

## 4. Correction 2 — Capability/resource ownership

### 4.1 The contradiction, precisely

- `expected_resources(required, write_entities)` (`architecture.py:304-317`) returns
  `resources_for(cap)` for each required capability **plus** the names of write
  entities when `cap.inventory_management` is required.
- `resources_for("cap.inventory_management") == ()`.
- So Mozilla's scope `["website"]` is produced by an *entity name*, passes
  `validate_decision` (`validator.py:643-662` computes the same set), and is **not
  owned by any capability**.
- B2.1.1's schema checkpoint would then look for a plan resource or an approved
  schema for `website`; an approval could not legally name it either, because
  `permitted_resources` must be `⊆ resources_for(permitted_capabilities)`
  (`assumptions.py:223`).

### 4.2 The rule (pipeline-level, additive, no semantic change)

The descriptor authorises resources through capabilities; entity-derived names are a
*hint* about what the observed write touches, never an authorization. The pipeline
therefore enforces a check the semantic validator does not:

```python
# site_pipeline/gate.py
def unowned_scope_resources(decision, required):
    owned = set()
    for capability in required:
        owned.update(catalogue.resources_for(capability))
    scope = set(decision["backend_scope"]["resources"])
    return sorted(scope - owned)
```

- Non-empty → `RefusedResult`, code
  `reconstruction.refused.capability_without_resources`, exit 3, listing the
  capability, the scope entries and the remediation.
- The remediation is explicit and **not** a bypass: extend
  `signals.CAPABILITY_RESOURCES` for `cap.inventory_management` (a B1.3-level change
  to `site_semantics`), or treat the reference as frontend-only.

**Mozilla's outcome in B2.2:** refused. There is no approved path to generate a
`website` table, and the design does not invent one. This is the safe, explicit
outcome the brief asks for.

### 4.3 Why not "let the approval name it"

`permitted_resources` is validated against `resources_for(...)`; an entry naming
`website` under `cap.inventory_management` is **rejected at load** (verified: the
same mechanism rejected B2.1's `cart`/`cart_item`). So no approval can widen the
mapping, which is the property B1.1 was built for. The design must not add a second
path that accepts unowned names from a schema file — and it does not: §4.2 runs before
the schema checkpoint, and the checkpoint requires every schema resource to be in the
decision scope.

### 4.4 Invariants

- **C1** `scope.resources ⊆ ⋃ resources_for(required_capabilities)`.
- **C2** Every schema resource `deterministic` maps to exactly one required capability
  that owns it.
- **C3** A required capability owning no resource is a refusal, never a silent
  "resource derived from an entity name".
- **C4** `capability_without_resources` is `refused` (not `blocked`): no user-supplied
  artifact can fix it.

---

## 5. Correction 3 — CLI contract

### 5.1 Actual `main.py` (VERIFIED)

```python
import sys
from core.orchestrator import Orchestrator

def main():
    print("=" * 50)
    print("AI Developer")
    print("=" * 50)
    prompt = " ".join(sys.argv[1:]).strip() or input("Describe your project:\n\n")
    orchestrator = Orchestrator()
    success = orchestrator.build_project(prompt)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
```

### 5.2 `site_pipeline/cli.py` — complete and executable

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

USAGE = (
    "usage: main.py [--approvals PATH] [--demo] [--resume] "
    "[--interactive-approval] [--no-verify] <request>"
)


@dataclass(frozen=True)
class Options:
    approvals: Path | None = None
    demo: bool = False
    resume: bool = False
    interactive_approval: bool = False
    verify: bool = True


@dataclass(frozen=True)
class Command:
    prompt: str
    options: Options
    usage_error: str = ""
    help: bool = False


def parse_argv(argv):
    """Flags anywhere; every other token, in order, is the prompt."""
    tokens = list(argv)
    words = []
    approvals = None
    demo = resume = interactive = False
    verify = True
    wants_help = False
    usage_error = ""
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "--approvals" or token.startswith("--approvals="):
            if token.startswith("--approvals="):
                value = token.split("=", 1)[1]
            else:
                index += 1
                value = tokens[index] if index < len(tokens) else ""
            if not value:
                usage_error = "--approvals requires a path"
                break
            approvals = Path(value)
        elif token == "--demo":
            demo = True
        elif token == "--resume":
            resume = True
        elif token == "--interactive-approval":
            interactive = True
        elif token == "--no-verify":
            verify = False
        elif token == "--help":
            wants_help = True
        elif token.startswith("--"):
            usage_error = f"unknown option {token!r}"
            break
        else:
            words.append(token)
        index += 1
    options = Options(
        approvals=approvals,
        demo=demo,
        resume=resume,
        interactive_approval=interactive,
        verify=verify,
    )
    return Command(prompt=" ".join(words).strip(), options=options,
                   usage_error=usage_error, help=wants_help)
```

`--no-verify` sets `verify=False`, used **only** to skip browser verification; build
and install still run unless separately configured (they are not configurable in
B2.2).

### 5.3 `main.py` after the change — complete and executable

```python
import sys
from pathlib import Path

from core.orchestrator import Orchestrator
from core.website_request import parse_website_request
from site_pipeline import ReconstructionConfig, reconstruct_website
from site_pipeline.cli import USAGE, parse_argv

HEADER = "=" * 50


def main():
    print(HEADER)
    print("AI Developer")
    print(HEADER)

    command = parse_argv(sys.argv[1:])
    if command.help:
        print(USAGE)
        return 0
    if command.usage_error:
        print(command.usage_error)
        print(USAGE)
        return 1

    prompt = command.prompt or input("Describe your project:\n\n")
    request = parse_website_request(prompt)
    if request is None:
        # Unchanged legacy path: the generic planner sees exactly the prompt.
        return 0 if Orchestrator().build_project(prompt) else 1

    slug = request.domain.replace(":", "_") or "reference"
    config = ReconstructionConfig.from_options(
        command.options, output_dir=Path("f23_audit") / slug
    )
    result = reconstruct_website(request, config=config, log=print)
    for line in result.console_lines():
        print(line)
    return result.exit_code


if __name__ == "__main__":
    sys.exit(main())
```

Fixes versus B2.1.1: `Path` imported; `command.help` is a declared field; `USAGE`
exists; `parse_argv` returns a `Command` with the declared shape; `input()` is still
used when the prompt is empty (legacy behaviour preserved).

### 5.4 Exact legacy behaviour

| Input | Today | After B2.2 |
| --- | --- | --- |
| `main.py build a blog` | prompt `"build a blog"` → generic planner | identical |
| `main.py https://x.com` | URL request → `build_website` | URL request → `reconstruct_website` |
| `main.py https://x.com --demo` | prompt `"https://x.com --demo"` → no separator → `parse_website_request` returns `None` → **generic LLM planner** | `--demo` stripped; demo reconstruction |
| `main.py https://x.com, make it blue` | URL + instructions | identical (comma preserved in the prompt) |
| `main.py --demo` (no prompt) | prompt `"--demo"` → generic planner | `usage_error` absent, `prompt=""` → `input()`; demo applies to whatever is typed |
| `main.py --nope https://x.com` | treated as prose → generic planner | usage error, exit 1, **no** generation |

The third row is the only intentional behaviour change, and it is the bug being fixed
(§2.1). It is recorded in §12.

### 5.5 Exit-code propagation

`reconstruct_website` returns a result with `exit_code ∈ {0,2,3,4}`; `main()` returns
it unchanged. `Orchestrator.build_project`/`build_website` keep returning `bool`
(`result.ok`). One legacy path (`request is None`) keeps `0/1`. No `sys.exit` exists
inside the pipeline.

---

## 6. Correction 4 — Approval and schema binding

### 6.1 Three-way binding (solved contradiction from B2.1.1 §2.5)

B2.1.1 said "every approved field must carry an `approval_id` … whose
`permitted_capabilities` include the resource's capability" but did not state whether
the resource name must also appear in `permitted_resources`, nor the inheritance rule.
Final rule:

```
for each resource R in product_schema.resources:
  E = ledger.get(R.approval_id)            # required, must exist and be approved
  R.name        in  R.decision_scope                      (C1, §4.2)
  R.capability  in  E.permitted_capabilities              (authorisation)
  R.name        in  E.permitted_resources                 (explicit resource grant)
  for each field F of R:
      owner = F.approval_id or R.approval_id              (INHERITED by default)
      E2 = ledger.get(owner)
      R.capability in E2.permitted_capabilities
      if F.approval_id and F.approval_id != R.approval_id:
          # a field may cite a *second* approval, but never a different capability
          R.capability in E2.permitted_capabilities and R.name in E2.permitted_resources
```

- **`approval_id` scope: per resource, inherited by every field.** A field may
  override with its own `approval_id`, which must satisfy the same three conditions.
- A capability approval **never** authorises a resource it does not list, and never
  authorises a field the schema does not name.
- The ledger entry's `permitted_resources` may be wider than the schema (a cart
  approval covering both `order` and `order_line` while the schema defines only
  `order`); it may never be narrower.

### 6.2 Strict schema validation (reject, never coerce)

`product_schema.json` is validated against a closed key set. Unknown or contradictory
keys are rejected — the opposite of the ledger's behaviour (`_validate_entry` ignores
unknown keys, verified), which is exactly why the schema is a separate artifact.

```python
RESOURCE_KEYS = {
    "name", "capability", "api_path", "approval_id", "basis",
    "fields", "relationships", "access", "operations", "plan_sha256",
    "reconstruction_id", "plan_id",
}
FIELD_KEYS = {
    "name", "type", "required", "default", "max_length", "choices",
    "relation", "related_to", "on_delete", "basis", "approval_id", "sensitivity",
}
TOP_KEYS = {
    "product_schema_version", "reconstruction_id", "plan_id", "plan_sha256",
    "approval_id", "resources",
}
```

Rejections (all `RefusedResult`, `refused.schema_invalid`):

- unknown key at any level;
- `product_schema_version` not `"1.0"`;
- missing `plan_sha256`, `reconstruction_id`, `plan_id`, or `approval_id`;
- a resource with `basis != "approved"` (a copied proposal says `"proposed"`);
- a field whose `basis != "approved"`;
- `operations` enabling an operation the decision's writes do not permit;
- `access.mode` missing, unknown, or `public_read_only` with writes or with a field
  whose `sensitivity == "personal"`;
- contradictory `relation`/`type` (e.g. `relation: "fk"` with `type: "text"`);
- `related_to` naming a resource outside the schema;
- duplicate resource or field names; >8 resources; >16 fields per resource;
- `name` failing `core.domain.NAME_RE` or a Python keyword or reserved
  (`id`, `pk`, `created_at`).

Two cases are **blocked** rather than refused because the user can fix them by
editing the file: missing `plan_sha256` → `blocked.plan_hash_required`; a resource the
decision scope contains but the schema omits → `blocked.missing_approved_schema`.

### 6.3 Canonical `plan_sha256`

```python
import hashlib, json

def plan_sha256(plan: dict) -> str:
    payload = json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

- **Present in every artifact that binds to a plan:** `approval_requests.json`,
  `product_schema.json`, `schema/schema.json`, `backend_spec.json`, and
  `result.json` (`identity.plan_sha256`). `semantics/decision.json` is produced by
  `site_semantics` and is **not** extended; `schema/schema.json` carries the hash and
  cites the decision.
- **Absent or invalid:** pipeline-written artifacts missing it are an internal error
  (`failed.plan_hash_missing`, exit 4). A user artifact with an absent/malformed hash
  is `blocked.plan_hash_required` (exit 2) with instructions to regenerate it from
  `approval_requests.json`. A well-formed hash that does not match the loaded plan is
  `refused.stale_plan` (exit 3).
- The hash is computed over the plan **as loaded**, after `validate_plan` (which does
  not mutate it — verified by reading `validate_plan`; it only reports). No
  normalisation beyond canonical JSON.

---

## 7. Correction 5 — Offline static baseline

### 7.1 Reproducible, network-free fixture path

`load_plan` accepts a filesystem path and returns the document when `plan_version` is
present (`website_inspired/generate.py:351-380`). The baseline and the regression test
therefore never inspect, never resolve DNS and never touch the network.

`ReconstructionConfig` gains `plan_path: Path | None`; when set, step 1 is skipped and
the plan is loaded from disk (this is also the `--resume` mechanism, unified).

```python
# tests/site_pipeline/harness.py
from pathlib import Path

from website_inspired.brief import build_brief, validate_brief
from website_inspired.generate import check_project, generate_project, write_artifacts
from website_inspired.generate import load_plan
from website_plan import validate_plan
from website_plan.report import write_artifacts as write_plan_artifacts


def static_from_plan(plan_path: Path, out_dir: Path, output_root: str = "output"):
    """The Phase 5/6 static path, exactly, with no inspection and no network."""
    plan = load_plan(str(plan_path), artifacts_dir=out_dir)
    report = validate_plan(plan)
    if not report.ok:
        raise AssertionError(report.errors[0].message)
    write_plan_artifacts(plan, report, out_dir)

    brief = build_brief(plan)
    problems = validate_brief(brief, plan)
    if problems:
        raise AssertionError("; ".join(problems[:3]))
    write_artifacts(brief, out_dir)

    project = generate_project(plan=plan, brief=brief, output_root=output_root)
    problems = check_project(project)
    if problems:
        raise AssertionError(problems[0])
    return project
```

`load_plan` returns early for a plan file **without validating it**, which is why the
harness calls `validate_plan` explicitly — a subtlety B2.1.1 missed.

### 7.2 Baseline capture order

Captured **before** the `core/orchestrator.py` delegation, by running the harness on
`f22_audit/python.org/plan/website_plan.json` and
`f23_audit/blog.python.org/website_plan.json` into `output/`, then recording:

```json
{
  "fixture": "f22_audit/python.org/plan/website_plan.json",
  "plan_sha256": "<canonical hash>",
  "project_name": "<from _safe_project_name>",
  "files": {"<relative path>": "<sha256>"},
  "file_count": 0,
  "excluded": ["frontend/node_modules/**", "frontend/dist/**", "**/__pycache__", "**/*.pyc"],
  "routes": {"/": "page-home", "/about/": "page-about"},
  "artifact_inventory": ["f23_audit/python.org/website_brief.json", "..."],
  "build": {"command": ["npm", "run", "build"], "returncode": 0, "dist_entry": "index.html"},
  "verification": {"ok": true, "checks": [{"name": "...", "status": "passed"}]}
}
```

If the baseline is captured after the edit, the test is worthless; this is protected by
writing the baseline file and asserting in the test that its `plan_sha256` matches the
fixture (so a silently regenerated baseline cannot hide a regression).

### 7.3 Comparison, tier by tier

| Tier | Compares | Exactness |
| --- | --- | --- |
| fast (no Node) | **complete generated file-content manifest** (`{path: sha256}` over every file except `node_modules`, `dist`, `__pycache__`, `*.pyc`, `db.sqlite3`) | exact equality, including count; a missing **or extra** file fails |
| fast | **route map** from `website_inspired.frontend.route_map(brief)` | exact equality with the baseline map and with every plan route |
| fast | **artifact inventory** under `f23_audit/<slug>/` | exact equality modulo the semantic allowlist (`semantics/*`, `result.json`, `result.md`) |
| slow (`slow`) | **build result** (`install_dependencies` + `build_frontend`) | `returncode == 0`; `dist/index.html` present; the shipped source-module set equals the baseline (bundle hashes may differ) |
| slow | **verification result** (`verify_project(...).to_dict()`, timings/paths/screenshot names stripped) | `ok`, same check names and statuses |
| fast | **existing output preservation** | a previously published `output/<project>` is byte-identical after a blocked/refused/failed run; the static run publishes to the same path it names in `result.json` |

No assertion depends on console text or on function-call arguments.

---

## 8. Correction 6 — Atomic output and artifact invariants

### 8.1 Four artifact classes (previously conflated)

| Class | Paths | Written when | Survives a failed run |
| --- | --- | --- | --- |
| **audit** | `f23_audit/<slug>/{inspection,spec,website_plan.*,semantics/*,schema/*,approval_requests.json,result.json,result.md}` | as each stage completes; `result.*` last | yes — this is the explanation |
| **staging** | `output/.staging/<reconstruction_id>/<project>/` | only after the gate allows; removed on failure | **no** — always discarded |
| **published** | `output/<project>/` (or `output/<project>-<reconstruction_id>/`) | atomic rename from staging after all checks pass | yes — never touched by a failing run |
| **forbidden** | `output/<project>/{backend,frontend}/**` written directly; brief/screenshots on non-`ok` | — | never created |

### 8.2 Staging and atomic publication

```python
def publish(project, output_root: Path, reconstruction_id: str) -> Path:
    """Move a fully checked staged project into place; never overwrite."""
    name = project.root.name
    target = output_root / name
    if target.exists():
        target = output_root / f"{name}-{reconstruction_id}"
    if target.exists():
        raise OutputCollision(f"{target} already exists; refusing to replace it")
    os.replace(project.root, target)   # same volume: output/.staging is under output/
    return target
```

Sequence, exactly:

1. `staging_root = output/.staging/<reconstruction_id>` (created fresh; if it exists
   from an interrupted run, it is used and cleared — it is temporary by definition).
2. `generate_project(..., output_root=staging_root)`.
3. `check_project`, `install_dependencies`, `build_frontend`, `verify_project` — all
   against the staged path.
4. `publish(...)`; update `project.root`, refresh `routes`/`dist` accessors.
5. On any exception: `shutil.rmtree(staging_root, ignore_errors=True)`; `result.json`
   records `staging_discarded: true`; `output/<project>` is untouched.
6. A blocked/refused run never creates `output/.staging` at all.

Windows note: `os.replace` on a directory succeeds only when the target does not
exist, which the collision check guarantees; staging lives under `output/`, so the
rename is same-volume.

### 8.3 Invariants

- **A1** No new `output/<project>` for blocked/refused/failed.
- **A2** A previous successful `output/<project>` is never modified or deleted.
- **A3** `output/.staging/**` contains nothing after a run (success or failure).
- **A4** `result.json` is the last artifact written and states the final status.
- **A5** Audit artifacts are additive; a blocked run never truncates a previous
  brief/screenshot set.
- **A6** A run that cannot publish (`OutputCollision`) is `failed.publish_collision`,
  with the staged project discarded — never merged.

---

## 9. Correction 7 — Interactive approval

### 9.1 Why an id alone is insufficient

Typing `rec-2f63b8515e8e` proves the user can copy an identifier; it does not prove
they saw that approval grants `cap.persistent_cart` **and** `cap.order_creation`,
resources `order`/`order_line`, operations `create` for both, and a schema with named
fields. That is the same "broad approval becomes wider permission" defect B1.1 fixed
at the data layer, reappearing at the UI layer.

### 9.2 Final interaction contract

Before any prompt, print the **complete** grant, grouped:

```
Approval 1 of 1
  id:            approval-cart-1
  site:          rec-2f63b8515e8e
  statement:     "The owner approved a persistent shopping cart and order creation …"
  capabilities:  cap.persistent_cart, cap.order_creation
  resources:     order, order_line
  operations:    order.create, order_line.create      (reads: none)
  schema:
    order:      reference:str!, total:decimal!, status:str=new
    order_line: order:fk->order!, label:str!, quantity:int!
  access:      none approved  ->  this request cannot be generated until an access
               mode is approved (public_read_only | session_scoped)
```

Then:

1. The user must type the exact phrase `APPROVE approval-cart-1` (id included).
2. Any other input → no file written, exit 2, and the prompt is not retried (a
   second identical prompt would normalise consent).
3. If `schema_proposal` exists, the shown schema is marked `proposed`; the written
   `product_schema.json` keeps `basis: "proposed"` for every field, so the user must
   edit and re-run. The pipeline never flips `basis` to `approved`.
4. The printed grant is also written verbatim into `approval_requests.json` under
   `displayed`, so the accepted consent and the shown text can be compared later.
5. `--demo` is **not** offered in this flow: a demo is a different request, not a
   fallback from an approval prompt.

Invariant **P1**: the set of capabilities/resources/operations written by the
interactive flow equals the set printed, and equals the set validated by
`approval.bind` — a test compares the three.

---

## 10. Correction 8 — Contract audit and contradictions resolved

| # | Contradiction | Resolution |
| --- | --- | --- |
| 1 | §2 schema says "approved fields may generate"; §3 BackendSpec §9.5 in B2.1 allowed `reads=True` and any scope resource | §3 disables reads by default; §4 refuses unowned resources; §6 requires a three-way binding before a field is generatable. |
| 2 | B2.1.1 `drf_operations(..., reads=True, partial_update=True)` vs "no hidden permissions" | Deleted. Replaced by `OperationPolicy` with all-False defaults and `derive()` that raises on contradictions (§3.2). |
| 3 | `partial_update` was implied by `edit` | Now an explicit opt-in (`"partial_update" in access.read/write set`), and `http_method_names` omits `"patch"` when off. |
| 4 | Schema `approval_id` per field vs per resource | Per resource, inherited by fields; field override allowed only under the same capability. (§6.1) |
| 5 | `plan_sha256` mentioned in 2 artifacts, required in 5 | Listed explicitly (§6.3), with absent/invalid behaviour per artifact class. |
| 6 | `--no-verify` used but undeclared | Declared in `Options`/`parse_argv`, scope limited to verification (§5.2). |
| 7 | `Command.help` read but not declared | Declared (§5.2). |
| 8 | `Path` missing in `main.py` example | Added (§5.3). |
| 9 | "blocked runs write no output" vs inspection/spec artifacts | Four artifact classes with an explicit table (§8.1). |
| 10 | "`plan_id` enables persistence" (B2.1) vs formulas | Withdrawn; both ids change per inspection (§2.2). |
| 11 | `gap` between `validate_decision` accepting entity-derived resources and capability ownership | Pipeline adds `unowned_scope_resources` refuse (§4.2). |
| 12 | Static equivalence by console text | Replaced by content manifest/routes/inventory/build/verification (§7.3). |
| 13 | B2.1.1 claimed `verify_project` was optional yet T1 slow tier required it | `--no-verify` only affects browser verification; the slow tier explicitly runs it. |
| 14 | §12 phase order vs §9 conditions (baseline before edit) | B2.2 step 0 is baseline capture; the delegation edit is step 1 (§12). |

### 10.1 Final module contracts

| Module | Public contract | Failure mode |
| --- | --- | --- |
| `site_pipeline/cli.py` | `parse_argv(argv) -> Command`; `USAGE` | returns `usage_error`, never raises |
| `site_pipeline/config.py` | `ReconstructionConfig(output_dir, plan_path=None, max_pages=8, max_depth=1, inspection_timeout=180.0, approvals_path=None, allow_demo=False, resume=False, interactive_approval=False, verify=True)`; `from_options(options, output_dir)` | `ValueError` only for programmer error |
| `site_pipeline/pipeline.py` | `reconstruct_website(request, *, config, log) -> ReconstructionResult` | returns results; raises only on internal bugs |
| `site_pipeline/gate.py` | `authorize(decision, analysis, plan, ledger, *, acknowledge_demo) -> GateResult`; `unowned_scope_resources(decision, required) -> list[str]` | returns violations |
| `site_pipeline/approval.py` | `bind(ledger, plan) -> (ledger, identity)`; `bind_schema(schema, ledger, decision) -> None`; `request_payload(...) -> dict` | `ApprovalBindingError` → blocked/refused |
| `site_pipeline/result.py` | `status ∈ {ok,blocked,refused,failed}`, `code`, `ok`, `exit_code`, `to_dict`, `console_lines` | — |
| `site_pipeline/fullstack/schema.py` | `prove(plan, decision, approved_schema, spec, ledger) -> SchemaProof` | `SchemaError(code)` |
| `site_pipeline/fullstack/policy.py` | `OperationPolicy`, `derive(...)`, `READ_*` | `PolicyError` |
| `site_pipeline/fullstack/backend.py` | `ScopedDomainGenerator.generate_backend(workspace, contract, policies)` | `DomainGenerationError` |
| `site_pipeline/artifacts.py` | `write_gate`, `write_schema`, `write_result`, `write_approval_requests` | OSError → failed |

### 10.2 Result codes (closed set)

```
blocked.needs_user_input | blocked.provisional_unacknowledged | blocked.approval_rejected
blocked.missing_approved_schema | blocked.plan_hash_required | blocked.missing_access_model
refused.decision_invalid | refused.route_architecture_mismatch | refused.capability_without_resources
refused.scope_mismatch | refused.schema_invalid | refused.schema_conflict | refused.stale_plan
refused.output_exists | refused.unknown_route | refused.full_stack_not_enabled
failed.inspection_or_plan | failed.plan_invalid | failed.analysis | failed.analysis_invalid
failed.decision | failed.brief | failed.generation | failed.install | failed.build
failed.publication | failed.verification | failed.resume_without_plan | failed.plan_hash_missing
```

Mapping: `blocked → 2`, `refused → 3`, `failed → 4`, `ok → 0`, usage → 1.

---

## 11. Security invariants (consolidated)

1. `generation_gate` is the only authorisation boundary; the route table has no
   fallback and `full_stack_not_enabled` is a first-class refusal in B2.2.
2. No API operation is enabled by default; reads require an explicit access policy.
3. `public_read_only` forbids writes and personal fields.
4. A write-needing scope without an approved access mode is blocked, never generated.
5. Scope resources must be owned by a required capability; entity-derived names are
   refused.
6. A schema resource must be in the decision scope, owned by its declared capability,
   and named in `permitted_resources` of the exact approval entry.
7. No pipeline component sets `explicit_approval`, `basis`, or `access` to an
   approved value; only the user does.
8. `plan_sha256` binds every schema/backend artifact to one plan; mismatch refuses.
9. `output/<project>` is never overwritten; publication is an atomic rename of a
   fully checked staged project.
10. Blocked/refused runs create no project output and discard staging.
11. Forged decisions on disk are re-validated before the gate.
12. Every result is serialisable, code-stable, and explains what was and was not
    exercised.

---

## 12. Failure-mode matrix

| Trigger | Status | Code | Exit | Project output | Audit artifacts |
| --- | --- | --- | --- | --- | --- |
| Commerce reference, no approval | blocked | `blocked.needs_user_input` | 2 | none | inspection, spec, plan, semantics, gate, result |
| Provisional demo, no `--demo` | blocked | `blocked.provisional_unacknowledged` | 2 | none | + gate |
| Approval names another reconstruction / host-only when id exists | blocked | `blocked.approval_rejected` | 2 | none | + approval_requests |
| Approved cart scope, no schema | blocked | `blocked.missing_approved_schema` | 2 | none | + schema/proposal |
| Approved cart, write access, no access mode | blocked | `blocked.missing_access_model` | 2 | none | + schema |
| `product_schema.json` missing/invalid hash | blocked | `blocked.plan_hash_required` | 2 | none | + schema/proposal |
| Decision forged (blocked state + route) | refused | `refused.decision_invalid` | 3 | none | + gate |
| Route ↔ architecture mismatch | refused | `refused.route_architecture_mismatch` | 3 | none | + gate |
| Mozilla-style unowned scope resource | refused | `refused.capability_without_resources` | 3 | none | + gate |
| Schema enables an operation outside scope | refused | `refused.schema_invalid` | 3 | none | + schema |
| Schema type conflicts with plan | refused | `refused.schema_conflict` | 3 | none | + schema |
| Schema/pipeline hash mismatch | refused | `refused.stale_plan` | 3 | none | + result |
| Target project directory exists | refused | `refused.output_exists` | 3 | previous intact | + result |
| Full-stack route before B2.4 | refused | `refused.full_stack_not_enabled` | 3 | none | + gate |
| Inspection/spec/plan failure | failed | `failed.inspection_or_plan` | 4 | none | partial |
| Analysis raises | failed | `failed.analysis` | 4 | none | inspection/spec/plan |
| Generator raises during static build | failed | `failed.generation` | 4 | previous intact; staging discarded | + result |
| Rename fails (locked target) | failed | `failed.publication` | 4 | previous intact; staging discarded | + result |
| `--resume` with no plan | failed | `failed.resume_without_plan` | 4 | none | + result |

---

## 13. Test matrix (exact expected results)

No test in this table has been executed; these are the required outcomes for B2.2+.

| ID | Test (proposed name) | Expected |
| --- | --- | --- |
| T0 | existing `test_site_semantics`, `test_site_spec test_website_plan test_website_inspired test_website_request` | unchanged pass counts (86/1 skip, 184) — **baseline from B1.1, not re-run here** |
| T1.1 | `test_static_manifest_matches_baseline[python.org]` | exact `{path: sha256}` equality; 0 missing, 0 extra |
| T1.2 | `test_static_manifest_matches_baseline[blog.python.org]` | same |
| T1.3 | `test_route_map_matches_plan_and_baseline` | every declared route present; map equal to baseline |
| T1.4 | `test_artifact_inventory_is_exact` | inventory == baseline ∪ semantic allowlist |
| T1.5 | `test_previous_output_preserved` (`slow`) | pre-seeded project byte-identical |
| T1.6 | `test_build_and_verify_unchanged` (`slow`) | build rc 0; verification `ok`, same check names |
| T1.7 | `test_baseline_is_from_the_fixture` | baseline `plan_sha256` == fixture hash |
| T2.1 | `test_gate_matrix` (2 arch × 3 states × 4 routes) | only `decided`+matching route allowed |
| T2.2 | `test_no_generator_call_when_blocked` | spies on `generate_project`/`fullstack.run`: 0 calls |
| T3.1 | `test_forged_blocked_route_refused` | `refused.decision_invalid`, no output |
| T3.2 | `test_provisional_requires_ack` | blocked; with ack → static only |
| T3.3 | `test_full_stack_route_mismatch` | `refused.route_architecture_mismatch` |
| T3.4 | `test_mozilla_unowned_resource_refused` | `refused.capability_without_resources`, scope `["website"]` listed |
| T3.5 | `test_full_stack_disabled_in_b2_2` | `refused.full_stack_not_enabled` |
| T4.1 | `test_replay_across_reconstructions` | `blocked.approval_rejected` |
| T4.2 | `test_host_only_approval_refused` | `blocked.approval_rejected` |
| T4.3 | `test_unowned_permitted_resource_rejected` (`cart`,`cart_item`) | loader rejects; blocked |
| T4.4 | `test_schema_requires_explicit_resource_grant` | resource in capability but not `permitted_resources` → blocked |
| T4.5 | `test_field_approval_override_same_capability` | accepted; different capability → refused |
| T4.6 | `test_schema_unknown_key_rejected` | `refused.schema_invalid` |
| T4.7 | `test_schema_proposed_basis_rejected` | `refused.schema_invalid` |
| T4.8 | `test_plan_hash_absent_blocks` / `test_plan_hash_mismatch_refuses` | `blocked.plan_hash_required` / `refused.stale_plan` |
| T5.1 | `test_parse_argv_flags_anywhere` | prompt `"build a shop"`, `demo=True` for `["--demo","build","a","shop"]` |
| T5.2 | `test_parse_argv_unknown_flag` | `usage_error`, prompt unchanged, exit 1 path |
| T5.3 | `test_exit_codes` | ok 0, blocked 2, refused 3, failed 4, usage 1 |
| T5.4 | `test_bool_projection` | `build_project` returns `False` for all three non-ok |
| T5.5 | `test_legacy_prompt_unchanged` | non-URL prompt reaches `build_project` with the exact string |
| T6.1 | `test_operation_defaults_off` | all six flags False |
| T6.2 | `test_public_read_only_rejects_writes` | `PolicyError` |
| T6.3 | `test_public_read_only_rejects_personal_fields` | `PolicyError` |
| T6.4 | `test_session_scoped_blocked_without_access_model` | `blocked.missing_access_model` |
| T7.1 | `test_create_only_view_has_no_update_or_destroy` | source has no `UpdateModelMixin`/`DestroyModelMixin`/`ModelViewSet` |
| T7.2 | `test_partial_update_independent` | `edit` w/o partial → `PATCH` 405, `PUT` 200 |
| T7.3 | `test_urls_have_no_disabled_routes` | `PUT`/`DELETE` → 404 |
| T7.4 | `test_generated_tests_are_policy_shaped` | no DELETE in generated tests for create-only |
| T8.1 | `test_staging_removed_after_failure` | `output/.staging` empty |
| T8.2 | `test_no_output_on_blocked` | `output/<project>` absent |
| T8.3 | `test_previous_output_never_overwritten` | existing dir untouched; `refused.output_exists` |
| T8.4 | `test_atomic_publish` | after ok, project exists at reported path and staging is gone |
| T9.1 | `test_interactive_shows_full_grant` | printed capabilities/resources/operations/schema == request payload |
| T9.2 | `test_interactive_requires_phrase` | wrong input → no files, exit 2 |
| T10.1 | `test_canonical_plan_hash_is_stable` | two runs → same hash; reordered keys → same hash |
| T11.1 | `test_category_never_decides_architecture` | 4 categories × 2 architectures matrix |
| T12.1 | `test_fullstack_modules_do_not_import_static` | AST + `sys.modules` |
| T12.2 | `test_parent_generator_unchanged` | direct `DomainTemplateGeneratorAgent().generate_backend` output equals a pinned manifest |

---

## 14. Protected-file change inventory

| File | Change | Phase | Approval |
| --- | --- | --- | --- |
| `core/orchestrator.py` | **only** `build_website` body (276–409) → delegation returning `result.ok` | B2.2 | **needs explicit approval (C1)** |
| `main.py` | imports + `main()` body; header/`sys.exit` kept | B2.2 | user-facing CLI, not on the protected list (C8) |
| `site_semantics/*` | **none** | — | — |
| `agents/domain_generator.py` | **none** (subclass only) | — | — |
| `website_plan/*`, `website_inspired/*`, `site_spec/*`, `core/domain.py`, `core/website_request.py` | **none** | — | — |

No new package is created in this phase; `site_pipeline/` is proposed for B2.2 only.

---

## 15. Remaining limitations and unresolved decisions

**Unresolved decisions (block B2.4, not B2.2):**

- **D1 — Access model.** Choose: (a) generated `GET /api/session/` + CSRF bootstrap
  enabling `session_scoped`, (b) token authentication (unsuitable for anonymous
  carts), or (c) no write API (cart stays blocked). Until chosen, any write scope is
  `blocked.missing_access_model`.
- **D2 — `cap.inventory_management` mapping.** Extend
  `signals.CAPABILITY_RESOURCES` in a B1.3 phase, or accept that observed-authoring
  sites are refused. Not fixable from the pipeline without weakening ownership.
- **D3 — Forbidden resources.** `payment` (and `password`/`profile`-like names) are
  blocked by `core/domain.validate_resources` unless the description contains the
  word. The design refuses rather than writes the word into the description to bypass
  the guard. Decide whether an approved-capability exception is added to the contract
  layer (protected) or payment stays unsupported.
- **D4 — `account` resource.** Not in `FORBIDDEN_FEATURES`, but `owner_scoped` needs an
  auth flow that does not exist. Blocked with `blocked.missing_access_model` until D1.
- **D5 — Public read exposure.** `public_read_only` still exposes every row of a
  resource. Only acceptable for catalogue-like data with no personal fields; the
  policy enforces the field restriction but cannot judge business sensitivity — the
  user's approved `access` block is the decision.

**Limitations (accepted):**

- L1 Per-field provenance needs `spec/website_spec.json`; plan-only runs treat fields
  as `inferred` and require approval.
- L2 Approvals do not survive re-inspection; `--resume` is the only way to keep them.
- L3 `verify_project` needs Chromium; `--no-verify` and the `slow` marker exist for
  that.
- L4 The slow tier needs Node (`install_dependencies`/`build_frontend`).
- L5 Loopback fixtures require
  `InspectionLimits(address_policy=AddressPolicy(allow_loopback=True))`; production
  defaults stay `False`.
- L6 `SmokeTester._run_domain` internals were **not** read; its behaviour for
  multi-resource contracts is UNVERIFIED beyond the dispatch at `run()` and
  `load_project_contracts`.
- L7 `os.replace` on a directory is same-volume only; staging is under `output/` so
  this holds, but a custom `output_root` on another drive would fail
  (`failed.publication`).
- L8 No expiry policy exists (documented in B1.1).

---

## 16. Verdict

**READY FOR B2.2 — with a hard scope lock.**

The audited B2.1.1 design contained six real defects: implicit `reads=True`, a scope
that trusted entity-derived resources, an approval/schema binding that never required
the resource to appear in `permitted_resources`, a CLI example that could not run
(missing `Path`, undeclared `Command.help`, undeclared `--no-verify`), an ambiguous
artifact rule for blocked runs, and an interactive flow that accepted an id as
consent. All six are corrected above with contracts that match the source:
`WebsiteRequest.domain` exists (the brief's premise was wrong), `parse_argv` is
executable, `OperationPolicy` defaults every operation off, unowned scope resources
are refused before schema resolution, `plan_sha256` is defined canonically and carried
by five artifacts, publication is a staged atomic rename that never overwrites, and
interactive approval prints the full grant and requires a phrase.

B2.2 is ready **only** within this scope lock:

1. Gate, result contracts, CLI, artifact invariants, static route, offline baseline.
2. `full_stack_website` returns `refused.full_stack_not_enabled` — it is **not**
   implemented in B2.2, and no schema, access mode or Django generation is produced.
3. The static baseline is captured **before** the `core/orchestrator.py` delegation.
4. Conditions C1 (delegation), C5 (commerce blocks by default), C8 (`main.py`
   rewrite) are approved by the user.

B2.3/B2.4 remain blocked on D1 (access model), D2 (inventory mapping) and D3
(forbidden-resource policy). Those are product/security decisions, not design gaps,
and the design deliberately fails closed until they are made.
