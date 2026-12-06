# Phase B2.1 — Integration Architecture Design

**Status:** DESIGN ONLY. No source file was modified, created for production, or run
through a generator. This document proposes the integration of the Phase B1/B1.1
semantic core (`site_semantics/`, verdict READY FOR B2) into the existing URL-driven
reconstruction pipeline.

**Inputs read for this design** (read-only): `core/orchestrator.py`,
`core/website_request.py`, `website_plan/{adapter,planner,validator,generate,report}.py`,
`website_inspired/{generate,brief}.py`, `site_spec/builder.py`, `core/domain.py`,
`core/project_workspace.py`, `core/smoke.py`, `agents/{planner,domain_generator}.py`,
`site_semantics/*` and `PHASE_B1_1_HARDENING_REPORT.md`.

---

## 1. Executive summary

Today the URL path is a single hard-wired branch:

```
core.website_request.parse_website_request()
  -> Orchestrator.build_website()            core/orchestrator.py:276
       -> website_inspired.generate.load_plan()          website_inspired/generate.py:351
            -> site_inspection.runner.inspect_site()
            -> site_spec.builder.build_spec()            site_spec/builder.py:505
            -> website_plan.adapter.adapt()              website_plan/adapter.py:295
            -> website_plan.validator.validate_plan()    website_plan/validator.py:137
       -> website_inspired.brief.build_brief()           website_inspired/brief.py:994
       -> website_inspired.generate.generate_project()   website_inspired/generate.py:177
       -> website_plan.generate.install_dependencies()   website_plan/generate.py:323
       -> website_plan.generate.build_frontend()         website_plan/generate.py:363
       -> website_inspired.verify.verify_project()
```

It always produces the Phase 5/6 static React reconstruction. There is no
architecture decision, no authorization boundary, and no full-stack route.

B2.1 proposes one new package, `site_pipeline/`, that owns the *sequencing* only.
It calls the existing Phase 1–6 functions unchanged, inserts
`analyze → decide → validate → generation_gate` between plan and generation, and
dispatches to exactly one of three outcomes:

1. `static_reconstruction` → today's Phase 5/6 calls, byte-for-byte equivalent.
2. `full_stack_website` → a separate full-stack pipeline built on the same plan and
   the untouched generic Django generator.
3. **blocked** → a structured result, no generator, no output directory.

`Orchestrator.build_website` becomes a thin delegation to
`site_pipeline.reconstruct_website(...)`. That is the only change to a protected
file, it happens in B2.2, and it requires explicit approval (§11, A1).

---

## 2. Updated architecture

```
                         ┌──────────────────────────────────────────────┐
   user prompt ─────────▶│ core.website_request.parse_website_request   │
   "example.com"         │ -> WebsiteRequest(url, instructions)         │
                         └───────────────────┬──────────────────────────┘
                                             │ URL request
                         ┌───────────────────▼──────────────────────────┐
                         │ core.orchestrator.Orchestrator.build_project │
                         │  (unchanged: still the only entry point)     │
                         └───────────────────┬──────────────────────────┘
                                             │ delegation (B2.2, the only
                                             │ protected-file edit)
┌────────────────────────────────────────────▼───────────────────────────────────┐
│ site_pipeline.reconstruct_website(request, config)            [NEW]             │
│                                                                                │
│  ┌───────────────┐    ┌───────────────┐    ┌────────────────┐                  │
│  │ 1 INSPECT     │    │ 2 SPEC        │    │ 3 PLAN         │                  │
│  │ inspect_site  │───▶│ build_spec    │───▶│ adapt          │                  │
│  │ (SSRF guard,  │    │ (validated)   │    │ validate_plan  │                  │
│  │  limits)      │    └───────────────┘    └───────┬────────┘                  │
│  └───────────────┘   unchanged Phase 1–4           │                           │
│                                                    ▼                           │
│                              ┌─────────────────────────────────────┐           │
│                              │ 4 SEMANTIC ANALYSIS                 │           │
│                              │ site_semantics.analyze(plan)        │           │
│                              │  + validate_semantics               │           │
│                              │ SemanticAnalysis                    │           │
│                              └─────────────────┬───────────────────┘           │
│                                                ▼                               │
│                              ┌─────────────────────────────────────┐           │
│                              │ 5 ARCHITECTURE DECISION             │           │
│                              │ site_semantics.decide(analysis)     │           │
│                              │  + validate_decision                │           │
│                              │ ArchitectureDecision                │           │
│                              └─────────────────┬───────────────────┘           │
│                                                ▼                               │
│                        ╔═══════════════════════════════════════════╗           │
│                        ║ 6 GENERATION GATE  (mandatory, fail-closed)║          │
│                        ║ site_semantics.generation_gate(decision,   ║          │
│                        ║   acknowledge_demo=<explicit user flag>)   ║          │
│                        ║ + site_pipeline.gate.authorize(...)        ║          │
│                        ╚═══════════════════════╤═══════════════════╝           │
│                            allowed?             │                              │
│              ┌────────────────────┬────────────┴─────────────┐                │
│              ▼                    ▼                          ▼                │
│   ┌────────────────────┐  ┌─────────────────────┐  ┌──────────────────────┐   │
│   │ route               │  │ route                │  │ not allowed          │   │
│   │ static_reconstruction│ │ full_stack_website   │  │ -> BlockedResult     │   │
│   │                     │  │                      │  │    (no generator,    │   │
│   │ Phase 5/6, unchanged│  │ site_pipeline.       │  │     no output dir)   │   │
│   │ build_brief         │  │   fullstack.run()    │  │                      │   │
│   │ generate_project    │  │  ┌────────────────┐  │  │  + approval requests │   │
│   │ install/build/verify│  │  │ BackendSpec    │  │  │    bound to          │   │
│   │                     │  │  │ contract_from_ │  │  │    reconstruction_id │   │
│   │ NEVER imports       │  │  │ plan (as-is)   │  │  └──────────┬───────────┘   │
│   │ fullstack; NEVER    │  │  │ ScopedDomain   │  │             │               │
│   │ reaches it          │  │  │ Generator      │  │             │ user supplies │
│   └─────────┬───────────┘  │  │ (subclass)     │  │             │ approvals.json│
│             │              │  └────────────────┘  │             ▼               │
│             │              │  frontend: route shell│   ┌──────────────────┐    │
│             │              │  + scoped API client  │   │ re-run from the  │    │
│             │              │  + runtime smoke      │   │ SAME stored plan │    │
│             │              └──────────┬────────────┘   │ (no re-inspect)  │    │
│             ▼                         ▼                └────────┬─────────┘    │
│       ReconstructionResult(status=ok, route=..., artifacts)     └─────────────┘
└────────────────────────────────────────────────────────────────────────────────┘

Presentation category (brief["category"]["value"]: documentation|ecommerce|
editorial|marketing) is computed by the existing build_brief and is NEVER an input
to the gate. Architecture (decision["architecture"]: frontend_only|full_stack) is
NEVER written into the brief.
```

---

## 3. Orchestration sequence

`site_pipeline.reconstruct_website(request, config)` — one deterministic sequence,
one artifact directory (`f23_audit/<slug>/`), no retries, no fallbacks.

| # | Step | Call (existing / new) | Artifact | On failure |
|---|------|----------------------|----------|------------|
| 0 | Parse | `core.website_request.parse_website_request` (existing, already called by `build_project:411`) | — | not a URL request → never reaches this package |
| 1 | Inspect + spec + plan | `website_inspired.generate.load_plan(url, artifacts_dir, max_pages=8, max_depth=1, timeout=180.0)` (`generate.py:351`) — keeps SSRF guard, `InspectionLimits`, `BrowserGuard` | `inspection/`, `spec/`, plan JSON | `FailedResult(code="reconstruction.failed.inspection_or_plan")`; no generation |
| 2 | Validate plan | `website_plan.validator.validate_plan(plan)` (`:137`) | `website_plan.md`, validation report | `FailedResult(code="reconstruction.failed.plan_invalid")` |
| 3 | Semantic analysis | `site_semantics.analyze(plan, inspection=<parsed inspection.json>, ledger=<ledger or None>)` (`analyze.py:51`) | `semantics/semantics.json/.md` | `FailedResult(code="reconstruction.failed.analysis")` — **no static fallback** |
| 4 | Validate analysis | `site_semantics.validator.validate_semantics(analysis, plan)` (`:245`) | `semantics/validation.json` | `FailedResult(code="reconstruction.failed.analysis_invalid")` |
| 5 | Decide | `site_semantics.decide(analysis, allow_demo=<user flag>)` (`architecture.py:47`) | `semantics/decision.json/.md` | `FailedResult(code="reconstruction.failed.decision")` |
| 6 | Validate decision | `validate_decision(decision, analysis, plan)` (`:433`) | appended to validation report | `RefusedResult(code="reconstruction.refused.decision_invalid")` |
| 7 | **Gate** | `site_semantics.generation_gate(decision, acknowledge_demo=<user flag>)` (`:264`) then `site_pipeline.gate.authorize(...)` (§5.2) | `semantics/gate.json` | `BlockedResult` (§6) |
| 8a | Static route | `build_brief` (`brief.py:994`) → `validate_brief` (`:1058`) → `generate_project` (`:177`) → `check_project` (`:240`) → `install_dependencies` (`website_plan/generate.py:323`) → `build_frontend` (`:363`) → `verify_project` | brief, project, screenshots, verification | `FailedResult`; **no full-stack substitution** |
| 8b | Full-stack route | `site_pipeline.fullstack.run(...)` (§8) | BackendSpec, project, screenshots, verification | `FailedResult`; **no static substitution** |
| 9 | Return | `ReconstructionResult.to_dict()` + markdown | `result.json`, `result.md` | — |

**Where semantic analysis runs.** Exactly once, at step 3, after plan validation and
before any brief, contract, workspace or generated file exists. It must not run
earlier (no validated plan yet) and must not run after `build_brief` (the brief
already commits to a category and content). It runs from the *stored* plan on an
approval re-run, never from a fresh inspection (step 1 is skipped when the plan
artifact already exists and `config.reuse_plan` is true — see §7).

**Re-run loop.** A blocked result names the plan/reconstruction and the missing
requirements. When the user supplies `approvals.json`, the pipeline loads it
(`assumptions.load_file:281`), loads the *same* `website_plan.json`, and restarts at
step 3. No network, no re-inspection, no new `reconstruction_id`.

---

## 4. Exact integration points

### 4.1 The one protected-file edit (B2.2, requires approval A1)

`core/orchestrator.py:276-409` — `Orchestrator.build_website` body is replaced by a
delegation that moves (not rewrites) the existing body into `site_pipeline`:

```python
# core/orchestrator.py  (B2.2 diff, proposed)
    def build_website(self, request):
        """Delegate the URL reconstruction to the gated pipeline."""
        from pathlib import Path
        from site_pipeline import ReconstructionConfig, reconstruct_website

        slug = request.domain.replace(":", "_") or "reference"
        result = reconstruct_website(
            request,
            config=ReconstructionConfig(
                output_dir=Path("f23_audit") / slug,
                max_pages=8,              # unchanged
                max_depth=1,              # unchanged
                inspection_timeout=180.0, # unchanged
                allow_demo=bool(getattr(request, "allow_demo", False)),
            ),
            log=print,
        )
        for line in result.console_lines():
            print(line)
        return result.ok
```

Everything else in `build_website` (the `print` lines, the failure messages, the
`True`/`False` contract) is reproduced by `ReconstructionResult.console_lines()`.
`build_project` (`:411`) and `parse_website_request` are untouched; the URL branch
stays exactly where it is. No other method of `Orchestrator` changes.

**Why delegation instead of a new entry point.** Any second entry point is a second
place the gate can be forgotten. Delegation makes `generation_gate` unavoidable for
every existing caller (`main.py`, acceptance scripts, tests) without touching them.

### 4.2 Existing functions the pipeline calls (all unchanged)

| Purpose | Function | Location |
| --- | --- | --- |
| URL recognition / normalization | `parse_website_request`, `normalize_url` | `core/website_request.py:85,66` |
| Inspect → spec → plan | `load_plan` | `website_inspired/generate.py:351` |
| Plan validation | `validate_plan` | `website_plan/validator.py:137` |
| Plan artifacts | `write_artifacts` | `website_plan/report.py:191` |
| Generation plan projection | `to_generation_plan` | `website_plan/planner.py:124` |
| Pipeline readiness (informational only) | `pipeline_readiness` | `website_plan/planner.py:215` |
| Brief | `build_brief`, `validate_brief` | `website_inspired/brief.py:994,1058` |
| Static generator | `generate_project`, `check_project` | `website_inspired/generate.py:177,240` |
| Install / build / serve | `install_dependencies`, `build_frontend`, `serve_frontend` | `website_plan/generate.py:323,363,392` |
| Browser verification | `verify_project` | `website_inspired/verify.py` |
| Domain contract | `contract_from_plan` | `core/domain.py:374` |
| Generic Django generator | `DomainTemplateGeneratorAgent.generate_backend` | `agents/domain_generator.py:96` |
| Generic React generator (full-stack fallback path, not used by B2 route) | `generate_frontend` | `agents/domain_generator.py:591` |
| Blueprint | `PlannerAgent.create_blueprint` | `agents/planner.py:21` |
| Workspace | `ProjectWorkspace(project_name, base="output")` | `core/project_workspace.py:4` |
| Runtime smoke | `SmokeTester.run(project_root, plan)` | `core/smoke.py:1090` |
| Analysis | `analyze`, `validate_semantics` | `site_semantics/analyze.py:51`, `validator.py:245` |
| Decision | `decide`, `validate_decision`, `expected_resources` | `site_semantics/architecture.py:47,304`, `validator.py:433` |
| Gate | `generation_gate`, `EXECUTABLE_ROUTES` | `site_semantics/architecture.py:264,31` |
| Approvals | `load`, `load_file`, `revalidate`, `Assumption.binds` | `site_semantics/assumptions.py:239,281,258,108` |
| Semantic artifacts | `write_artifacts` | `site_semantics/report.py:191` |

### 4.3 New modules (proposed, none created in B2.1)

```
site_pipeline/
  __init__.py        exports: reconstruct_website, resume_with_approval,
                     ReconstructionConfig, ReconstructionResult,
                     BlockedResult, RefusedResult, FailedResult
  pipeline.py        reconstruct_website(), resume_with_approval(), artifact layout
  gate.py            authorize(decision, analysis, plan, ledger), route table
  approval.py        ApprovalBinding, request payloads, ledger loading/validation
  result.py          ReconstructionResult / BlockedResult / RefusedResult / FailedResult
  route.py           STATIC / FULL_STACK constants, closed dispatch table
  fullstack/
    __init__.py
    run.py           full-stack sequencing (§8)
    backendspec.py   WebsitePlan + decision -> BackendSpec
    backend.py       ScopedDomainGenerator(DomainTemplateGeneratorAgent)
    frontend.py      route-preserving frontend + scoped API client
    verify.py        full-stack verification (Django tests, build, runtime, browser)
  artifacts.py       deterministic writers for gate.json / result.json / result.md
```

`site_semantics/` is **not** modified by B2.1 or by the B2.2 slice, with one optional
exception flagged as A5 (`plan_id`/`reconstruction_id` fields on a ledger entry).

---

## 5. The gate

### 5.1 What the semantic gate already guarantees (B1.1)

`generation_gate(decision, *, acknowledge_demo=False)`:
- `needs_user_input` → `allowed: False`, `route: ""`, reasons from `blocking_reason`.
- `provisional` → `allowed: False` unless `acknowledge_demo=True`; then
  `route: "static_reconstruction"`, `demo: True`.
- `decided` → allowed only when `route ∈ EXECUTABLE_ROUTES`.
- unknown state or unknown route → `allowed: False`.

It returns a dict; it does not know about plans, briefs or generators.

### 5.2 `site_pipeline.gate.authorize` — the integration layer

```python
def authorize(decision, analysis, plan, ledger, *, acknowledge_demo=False):
    """Return GateResult(allowed, route, reasons, violations). Never raises."""
```

Checks, in order, each producing a stable violation code:

| # | Check | Code |
| --- | --- | --- |
| 1 | `validate_decision(decision, analysis, plan).ok` (errors only; warnings pass) | `gate.decision_invalid` |
| 2 | `generation_gate(decision, acknowledge_demo=acknowledge_demo)` | delegated reasons |
| 3 | route ↔ architecture consistency: `static_reconstruction` ⇔ `frontend_only`; `full_stack_website` ⇔ `full_stack` | `gate.route_architecture_mismatch` |
| 4 | `full_stack_website` requires `backend_scope.bounded is True` | `gate.scope_not_bounded` |
| 5 | `full_stack_website` requires `set(scope["resources"]) == set(expected_resources(required_capabilities, write_entities))` | `gate.scope_resource_mismatch` |
| 6 | every `decision["assumptions"]` id is present in the (revalidated) ledger and still `explicit_approval is True` | `gate.approval_missing` |
| 7 | `frontend_only` requires an empty `backend_scope["resources"]` | `gate.static_with_backend_scope` |
| 8 | `demo is True` implies a `provisional` decision and `acknowledge_demo` from the user, not the pipeline | `gate.demo_not_authorised` |
| 9 | route is in the closed dispatch table `route.py` | `gate.unknown_route` |

Check 5 recomputes the resource set from capabilities rather than trusting the
decision's own list — the same principle B1.1 applied inside `decide()`, restated at
the boundary because a decision may arrive from disk.

**No caller may read `decision["architecture"]` to choose a generator.** The dispatch
is `route.py`:

```python
ROUTES = {
    "static_reconstruction": static_route,   # website_inspired Phase 5/6
    "full_stack_website": fullstack.run,     # site_pipeline.fullstack
}
```
and `pipeline.py` calls `ROUTES[gate.route]`. There is no `else: static_route`, and
no `try: fullstack except: static`.

---

## 6. Error and blocked-result contracts

All results are plain JSON-serialisable dicts, written to
`f23_audit/<slug>/result.json` and returned to `build_website`.

### 6.1 `BlockedResult`

```json
{
  "status": "blocked",
  "code": "reconstruction.blocked.needs_user_input",
  "ok": false,
  "generated": false,
  "route": "",
  "exit_code": 2,
  "identity": {
    "reconstruction_id": "rec-1a2b3c4d5e6f",
    "plan_id": "wplan-9f8e7d6c5b4a",
    "origin": "https://dukadoll.com",
    "plan_path": "f23_audit/dukadoll.com/website_plan.json"
  },
  "decision": {
    "architecture": "frontend_only",
    "decision_state": "needs_user_input",
    "rule_id": "R1_COMMERCE_TRANSACTION",
    "confidence": 0.0,
    "blocking_reason": "the reference needs an operational workflow the inspection never exercised ...",
    "generation_conditions": ["..."],
    "unresolved_requirements": ["cap.persistent_cart", "cap.order_creation"]
  },
  "missing_requirements": [
    {
      "capability_id": "cap.persistent_cart",
      "label": "persistent cart",
      "why": "a cart link was observed but no cart storage was exercised",
      "classification": "essential_product_requirement",
      "evidence": ["ev-..."],
      "pages": ["page-/cart/"]
    }
  ],
  "approval_requests": [
    {
      "assumption_id": "assumption-cart-1",
      "site": "rec-1a2b3c4d5e6f",
      "statement": "The user approved a persistent shopping cart and order creation for this reconstruction.",
      "scope": "cart, order",
      "permitted_capabilities": ["cap.persistent_cart", "cap.order_creation"],
      "permitted_resources": ["cart", "cart_item", "order", "order_line"],
      "explicit_approval": false,
      "approved_by": "",
      "approved_at": "",
      "note": "set explicit_approval to true and sign it; resources are validated against the capabilities and may only narrow them"
    }
  ],
  "observed": {"pages": 8, "capabilities": 6, "forms": 0, "evidence": 41},
  "not_exercised": ["form submission", "control activation", "data mutation", "authentication"],
  "safe_next_steps": [
    "review f23_audit/dukadoll.com/semantics/semantics.md",
    "fill in approvals.json from approval_requests and set explicit_approval to true",
    "re-run: python main.py \"https://dukadoll.com\" --approvals f23_audit/dukadoll.com/approvals.json",
    "or request a demo explicitly: python main.py \"https://dukadoll.com\" --demo"
  ],
  "artifacts": {
    "plan": "f23_audit/dukadoll.com/website_plan.json",
    "semantics": "f23_audit/dukadoll.com/semantics/semantics.json",
    "decision": "f23_audit/dukadoll.com/semantics/decision.json",
    "gate": "f23_audit/dukadoll.com/semantics/gate.json"
  },
  "human_summary": "Blocked: the reference looks like a shop, but no purchase journey was exercised. Nothing was generated. An explicit, site-bound approval is required, or ask for a frontend-only demo."
}
```

Key properties: `route` is always `""`; `generated` is always `false`; there is no
`output/<project>` directory; `approval_requests` are **pre-filled but unsigned**
(`explicit_approval: false`) and `site` is already the reconstruction identity.

### 6.2 Other results

| Result | `status` | `exit_code` | `ok` | Trigger |
| --- | --- | --- | --- | --- |
| `ReconstructionResult` | `ok` | 0 | true | generation + verification passed |
| `BlockedResult` | `blocked` | 2 | false | gate refused (`needs_user_input`, provisional without ack, approval rejected) |
| `RefusedResult` | `refused` | 3 | false | gate allowed nothing it could trust: decision invalid, route/architecture mismatch, scope mismatch, unknown route, unsafe approval provenance |
| `FailedResult` | `failed` | 4 | false | an executing stage failed (inspection, spec, plan, analysis, generator, install, build, verification) |

Stable codes (never localised, never reused):

```
reconstruction.blocked.needs_user_input
reconstruction.blocked.provisional_unacknowledged
reconstruction.blocked.approval_rejected
reconstruction.refused.decision_invalid
reconstruction.refused.route_architecture_mismatch
reconstruction.refused.no_silent_fallback
reconstruction.refused.scope_mismatch
reconstruction.refused.unknown_route
reconstruction.failed.inspection_or_plan
reconstruction.failed.plan_invalid
reconstruction.failed.analysis
reconstruction.failed.analysis_invalid
reconstruction.failed.decision
reconstruction.failed.brief
reconstruction.failed.generation
reconstruction.failed.install
reconstruction.failed.build
reconstruction.failed.verification
```

**Never raise for a blocked or refused outcome.** `reconstruct_website` raises only
for programming errors (a `TypeError` in our own code). Every operational failure is
a `FailedResult`. `build_website` therefore keeps its historical `True`/`False`
contract: `result.ok`.

### 6.3 CLI / response shape

`main.py` gains (B2.2) three flags and maps the exit code:

```
--approvals PATH    load an approvals ledger (default: <out>/approvals.json if present)
--demo              explicit frontend-only demo request -> decide(allow_demo=True)
                    + acknowledge_demo=True
--resume            reuse the stored plan instead of re-inspecting
```

Printed output for a blocked run (this replaces today's silent success):

```
Website reconstruction request detected.
Reference URL: https://dukadoll.com
Pipeline: inspection -> specification -> plan -> semantics -> architecture decision -> gate
Semantics: 14 finding(s): 6 observed, 3 strongly inferred, 2 requirements, 3 unsupported
Decision: frontend_only / needs_user_input (rule R1_COMMERCE_TRANSACTION)
Generation blocked: the reference needs an operational workflow the inspection never exercised.
  Missing approval: persistent cart (cap.persistent_cart), order creation (cap.order_creation)
  Nothing was generated.
  Approval template: f23_audit/dukadoll.com/semantics/approval_requests.json
  Details: f23_audit/dukadoll.com/result.md
Project generation did NOT complete successfully.
```

---

## 7. Approval acquisition and identity binding

### 7.1 How approval is obtained

The pipeline never asks a model and never invents consent. Three sanctioned paths:

1. **File** — `approvals.json` next to the plan (or `--approvals PATH`):

```json
{"ledger_version": "1.0", "assumptions": [{
  "assumption_id": "assumption-cart-1",
  "site": "rec-1a2b3c4d5e6f",
  "statement": "The user approved a persistent shopping cart and order creation for this reconstruction.",
  "scope": "cart, order",
  "permitted_capabilities": ["cap.persistent_cart", "cap.order_creation"],
  "permitted_resources": ["cart", "cart_item", "order", "order_line"],
  "explicit_approval": true,
  "approved_by": "owner@example.com",
  "approved_at": "2026-11-23T10:00:00Z"
}]}
```

2. **Interactive** — `--interactive-approval` prints each `approval_request`, reads a
   line, and writes the ledger only after the user types the reconstruction id back
   (a typed confirmation, not a default-Yes prompt).

3. **API/tool** — the caller posts the same JSON; `site_pipeline.approval.parse`
   returns a `ReconstructionResult` (never a traceback) with
   `reconstruction.blocked.approval_rejected` and the specific
   `assumptions` error message.

Nothing in the pipeline ever sets `explicit_approval` to `true`. A template is
written with `false`, and the semantic layer would reject it as-is.

### 7.2 Binding an approval to a reconstruction identity

Existing identity material in the plan:

- `plan["source"]["reconstruction_id"]` = `"rec-" + sha256(origin + inspection.started_at + sorted URLs)[:12]` (`site_spec/builder.py:800`).
- `plan["source"]["plan_id"]` = `"wplan-" + sha256(origin + reconstruction_id + page ids)[:12]` (`website_plan/adapter.py:538`).
- `origin`, `url`, `final_url`.

Existing semantic binding:

- `Assumption.site` is required (`assumptions.py:186`).
- `normalise_site` (`:64`) reduces a URL to its host; any other value is kept.
- `binds(source)` (`:108`) accepts the entry when `site` equals any of
  `source_identities(source)` = origin / url / final_url / plan_id / reconstruction_id
  (`:74`).
- `revalidate(ledger, source)` (`:258`) re-runs each entry through
  `_validate_entry` and then requires `binds`, so a ledger approved for another site
  authorises nothing.

**B2.1 decision:** the pipeline always issues and requires
`site = reconstruction_id` when the plan carries one (falling back to `plan_id`, then
`origin`). Because `source_identities` includes `reconstruction_id`, a host-bound
approval ("dukadoll.com") still passes `binds()` — which is correct for the semantic
layer but too weak for the pipeline's policy. So `site_pipeline.approval.bind`
adds one stricter check on top of `revalidate`:

```python
def bind(ledger, plan):
    identity = reconstruction_identity(plan)   # reconstruction_id | plan_id | origin
    if identity.strength == "reconstruction_id":
        for entry in ledger.assumptions:
            if normalise_site(entry.site) != identity.value:
                raise ApprovalBindingError(
                    f"{entry.assumption_id}: the approval names {entry.site!r}; "
                    f"this reconstruction is {identity.value!r}. "
                    "Approvals are not transferable between inspections."
                )
```

This gives requirement 10 without touching `site_semantics`: a stronger identity is
used whenever one exists, and a host-only approval is refused when a
`reconstruction_id` is available. It also means **an approval does not survive
re-inspection** (a new `started_at` produces a new `reconstruction_id`). That is the
intended fail-closed behaviour and is stated in the blocked result's
`safe_next_steps`; `--resume` exists precisely so the user does not accidentally
re-inspect and invalidate their approval.

`reconstruction_id` is calculated from the inspection, so it is *stable for a given
inspection artifact* and changes when the reference is re-inspected. `plan_id` is
stable for a given spec/plan pair.

### 7.3 Replay defences (all already in B1.1, restated at the boundary)

- Entry with `explicit_approval != true` → rejected at load (`assumptions.py:192`).
- Capability whose topic words appear in neither statement nor scope → rejected (`:210`).
- Resource not owned by a permitted capability → rejected (`:223`).
- Site mismatch → rejected by `revalidate` (`:275`) and by `bind` (§7.2).
- Tampered `assumption_status` in the analysis → ignored by `decide()` (`architecture.py:47`, re-reads `approved` and requires `permits[cid] == assumption_id`).
- Cart approval granting payment/shipping/accounts → impossible: those resources are
  owned by capabilities the entry does not permit (`signals.py:360,353`).

---

## 8. Full-stack pipeline

`site_pipeline.fullstack.run(plan, analysis, decision, brief | None, config)` — reached
only through `ROUTES["full_stack_website"]`.

### 8.1 Sequence

1. **BackendSpec** (`fullstack/backendspec.py`) from the decision, not the plan's
   `project_type`:
   - resources = `decision["backend_scope"]["resources"]` (capability-derived).
   - fields/relationships = matching entries in `plan["resources"]` +
     `plan["resource_evidence"]` (observed/inferred only; unknown types already
     dropped by the adapter).
   - `allowed_operations` = `decision["backend_scope"]["write_operations"]` mapped
     from `<resource>.<op>`; read is always allowed.
   - `source_capability` per resource from `signals.CAPABILITY_RESOURCES`.
   - validation: every resource exists in the plan; every resource has ≥1 field and
     a valid snake_case name (`core.domain.NAME_RE`); `len(resources) ≤ MAX_RESOURCES`
     (8); no resource outside the scope; no capability outside `required_capabilities`.
2. **Contract** — `core.domain.contract_from_plan(generation_plan)` (`:374`) with a
   plan assembled by `website_plan.planner.to_generation_plan` (`:124`) and then
   overridden with the decision's `project_type="full_stack"`, resources and
   `scaffold="crud"`. `contract_from_plan` is unchanged.
3. **Blueprint** — `PlannerAgent.create_blueprint(plan)` (`agents/planner.py:21`),
   unchanged, to obtain the file inventory and task list.
4. **Backend** — `site_pipeline.fullstack.backend.ScopedDomainGenerator`
   (`DomainTemplateGeneratorAgent` **subclass**):

```python
class ScopedDomainGenerator(DomainTemplateGeneratorAgent):
    """Generic generator, restricted to the operations the decision authorised."""

    def __init__(self, allowed_operations, **kwargs):
        super().__init__(**kwargs)
        self.allowed = allowed_operations          # {"order": {"create"}, ...}

    def generate_backend(self, workspace, contract):
        super().generate_backend(workspace, contract)   # unchanged output
        for resource in contract.resources:
            rewrite apps/<resource>/views.py with only self.allowed[resource.name]
            rewrite apps/<resource>/urls.py accordingly
```

   The parent class is imported and never edited, so `generate_backend`/
   `generate_frontend` remain available to every existing caller. `www`-style CRUD
   beyond the authorised set (the `ModelViewSet` default that would otherwise permit
   update/delete) is removed deterministically.
5. **Frontend** — route-preserving shell from `website_plan.frontend`
   (`frontend_files`, `route_map`, `app_source`, `page_source`) plus one scoped API
   client and one create form per writable resource. The F20 tab shell
   (`agents/frontend_runtime.app_source`) is **not** used for this route, so no
   model-generated shell can quietly announce capabilities the scope excludes.
6. **Validation and runtime** — `ProjectValidatorAgent` (existing), `manage.py test`
   (generated per-app tests, existing), `SmokeTester.run` (`core/smoke.py:1090`),
   `build_frontend`, `verify_project`.
7. **Result** — `status="ok"`, `route="full_stack_website"`, backend/frontend states,
   scope echo.

### 8.2 How the full-stack route avoids the static generator

- Dispatch is the closed table in §5.2; `fullstack/__init__.py` does not import
  `website_inspired.generate`, `website_inspired.frontend`, `generate_project` or
  `build_brief`. A static-only module list is asserted by test
  (`test_fullstack_does_not_import_static_generator` scans the module AST and
  `sys.modules` after a run).
- A full-stack failure returns `FailedResult(code="reconstruction.failed.generation")`.
  There is no `except: static_route(...)` anywhere in `site_pipeline`.
- `gate.authorize` refuses `route="static_reconstruction"` when
  `architecture="full_stack"` (check 3), so a forged decision cannot downgrade.
- An output directory is created only by the route that was authorised; a refused or
  blocked run writes nothing under `output/`.

---

## 9. Data contracts

Ownership rule: each artifact is written by exactly one producer and is read-only
downstream. Presentation category belongs to the brief; architecture belongs to the
decision; neither is copied into the other.

### 9.1 `WebsitePlan` (existing, `plan_version 1.0`, `website_plan/adapter.py`)

Read: `source.{reconstruction_id, plan_id, origin, url, final_url}`,
`project.{name, project_type, title, purpose, language}`, `pages[]`,
`routes[]`, `navigation`, `components`, `design.tokens`, `assets`, `resources[]`
(`name, api_path, fields[{name,type,required}]`), `resource_evidence`, `unknowns`,
`unobserved_behaviour`, `capabilities`.
Unchanged; the semantic layer consumes it as-is and never writes to it.
`project.project_type` is **planning metadata** (derived from resource evidence); it
is not authorisation and is overridden by the decision.

### 9.2 `SemanticAnalysis` (existing, `semantics_version 1.0`)

`source` (identity echo), `inspection_sufficiency`, `intent{commerce,booking,…}`,
`evidence_index`, `entities[]`, `relationships[]`, `capabilities[]`
(`id, kind, classification, confidence, signal_groups, evidence, page_ids,
assumption_status, assumption_id`), `workflows[]`, `unknown_ledger[]`,
`assumptions{approved,rejected}`, `counters[]`, `provenance_summary`.
Classifications: `OBSERVED` / `STRONGLY_INFERRED` / `ESSENTIAL_PRODUCT_REQUIREMENT` /
`UNKNOWN_UNSUPPORTED`.

### 9.3 `ArchitectureDecision` (existing, `decision_version 1.1`)

`architecture ∈ {frontend_only, full_stack}`, `decision_state ∈ {decided,
provisional, needs_user_input}`, `executable: bool`, `generation_route ∈ {"",
static_reconstruction, full_stack_website}`, `required_capabilities[]`,
`unresolved_requirements[]`, `backend_scope{bounded, resources[], write_operations[],
explicitly_excluded[], excluded_capabilities[], note}`, `generation_conditions[]`,
`blocking_reason`, `assumptions[]`, `evidence[]`, `demo`, `plan_id`,
`reversal_conditions[]`.

### 9.4 `ApprovalLedger` (existing, `ledger_version 1.0`)

`assumptions[]` with `assumption_id, site, statement, scope,
permitted_capabilities[], permitted_resources[], explicit_approval,
approved_by, approved_at`. Human-authored only.

### 9.5 `BackendSpec` (new, `backend_spec/1.0`) — the B2.2 contract

```json
{
  "backend_spec_version": "1.0",
  "reconstruction_id": "rec-...",
  "plan_id": "wplan-...",
  "decision_version": "1.1",
  "architecture": "full_stack",
  "required_capabilities": ["cap.order_creation", "cap.persistent_cart"],
  "resources": [
    {
      "name": "order",
      "api_path": "orders",
      "source_capability": "cap.order_creation",
      "fields": [{"name": "total", "type": "decimal", "required": true}],
      "relationships": [{"from": "order_line", "to": "order", "kind": "fk", "on_delete": "CASCADE"}],
      "allowed_operations": ["create", "list", "retrieve"],
      "evidence": ["ev-..."]
    }
  ],
  "scope_echo": {"resources": ["order", "order_line"], "write_operations": ["order.create", "order_line.create"]},
  "excluded": ["payment processing (not approved)", "shipping integration (not approved)"],
  "validation": {"contract": "ok", "resources_within_scope": true, "operations_within_scope": true}
}
```

Invariants (validated before any file is written):
`set(resources) == set(scope_echo.resources)`;
`{(r, op) for r in resources for op in allowed_operations if op in create/edit/delete}
== set(scope_echo.write_operations)`; every `source_capability ∈
required_capabilities`; every resource exists in the plan.

### 9.6 Frontend input

Static route: the existing brief (unchanged) → `generate_project`.
Full-stack route: `plan` + `BackendSpec` → route-preserving pages, a generated
`api.js` bound to `BackendSpec` paths, and one create form per writable resource.
The brief is still produced (for brand, copy, design tokens and category), but it is
**not** allowed to grant capabilities; only `BackendSpec` drives data surfaces.

### 9.7 Separation of knowledge kinds

| Kind | Produced by | Lives in | May authorise? |
| --- | --- | --- | --- |
| Observed behaviour | inspection + analysis (`OBSERVED`, evidence at confidence 1.0) | `analysis.capabilities`, `entities` | Only observed **writes** (`write_evidence`) authorise a backend (`R2_OBSERVED_WRITES`). Observed read affordances never do. |
| Inferred behaviour | `STRONGLY_INFERRED` (≥2 independent groups) | `analysis.capabilities` | Never. It informs the brief and the UI, not the scope. |
| Approved product requirement | human ledger, revalidated + site-bound | `analysis.assumptions.approved`, `decision.required_capabilities` | Yes, and only through capability→resource mapping. |
| Unsupported / unknown | `UNKNOWN_UNSUPPORTED`, `unknown_ledger` | analysis, plan `unknowns` | Never. Reported to the user as "not exercised". |

The pipeline keeps these four apart in every result: `observed`, `not_exercised`,
`required_capabilities`, `excluded`.

---

## 10. Backward compatibility

1. **Same entry points.** `main.py`, `Orchestrator.build_project` and
   `parse_website_request` keep their signatures and behaviour. `build_website`
   returns the same `True`/`False`.
2. **Same inspection behaviour.** `load_plan` is called with the same
   `max_pages=8`, `max_depth=1`, `timeout=180.0`, the same `f23_audit/<slug>` layout,
   and therefore the same `InspectionLimits`, `BrowserGuard` and SSRF rules
   (`site_inspection/guard.py`, `limits.py`). No new network code.
3. **Same static generator.** For a `decided / frontend_only` plan the pipeline calls
   exactly `build_brief → validate_brief → generate_project → check_project →
   install_dependencies → build_frontend → verify_project`, with the same arguments,
   the same console lines and the same artifacts (`website_brief.*`,
   `verification.json/.md`, `screenshots/`). A regression test compares the artifact
   set and the ordered console lines against a baseline captured from the current
   code (§12, T1).
4. **Same category pipeline.** `build_brief` and its `documentation | ecommerce |
   editorial | marketing` classification are untouched. Note: the realised value for
   documentation sites is `"documentation"`, not `"docs"`.
5. **Same generic generators.** `agents/domain_generator.py` is imported, subclassed
   and not edited; `agents/planner.py`, `core/domain.py`, `website_plan/*` and
   `website_inspired/*` are unchanged.
6. **Additive artifacts only.** `semantics/`, `gate.json`, `result.json`, `result.md`
   and (new route) `backend_spec.json` are added next to existing artifacts. Nothing
   is rewritten or removed.
7. **One intentional behaviour change, flagged for approval (A2):** an ecommerce
   reference that today silently produces a static "demo" reconstruction will now be
   **blocked** until the user supplies an approval or asks for a demo with `--demo`.
   This is the point of the gate; it is listed as a compatibility break because it
   changes user-visible behaviour, not because it is accidental.
8. **Decision version tolerance.** `validate_decision` accepts `1.0` and `1.1`; the
   pipeline records the version and refuses to gate on a version it does not know
   (`gate.decision_invalid`).

---

## 11. Assumptions requiring your approval

| # | Assumption | Why it needs you | Default if approved |
| --- | --- | --- | --- |
| **A1** | **Modify `core/orchestrator.py:276` to delegate `build_website` into `site_pipeline`.** This is the only protected-file change and the only way to make the gate mandatory for existing callers. | The brief protects that file; delegation is the smallest possible edit (body replaced by one call) and moves the existing code rather than rewriting it. | Implemented in B2.2 with a golden-artifact test proving static equivalence. |
| **A2** | **Ecommerce/booking references block by default.** `decide()` is called with `allow_demo=False` unless the user explicitly asks for a demo (`--demo`). | Changes existing user-visible behaviour from "always builds something" to "blocks until approved". | Blocked by default; `--demo` produces a provisional demo only after the user's explicit flag is acknowledged in the same call. |
| **A3** | **New package name `site_pipeline/`.** | Names the integration layer; nothing in the repo uses it. | Create `site_pipeline/` as listed in §4.3. |
| **A4** | **Scoped backend via subclass, not via editing the generic generator.** `ScopedDomainGenerator` overrides `generate_backend` and rewrites `views.py`/`urls.py` to the authorised operations. | The generic generator emits a `ModelViewSet` (full CRUD); generating more write operations than approved would be the D2 defect at the codegen layer. Subclassing keeps the original intact. | Subclass in `site_pipeline/fullstack/backend.py`; original untouched. |
| **A5** | **Optional additive identity fields in the ledger** (`reconstruction_id`, `plan_id`), validated when present. | Strictly stronger than storing the reconstruction id in the `site` field; requires a small, additive change in `site_semantics/assumptions.py` (B2.2). | Not required for the first slice: `site = reconstruction_id` + `approval.bind` already satisfies requirement 10. Implement A5 only if you want approvals to survive re-inspection with the same plan. |
| **A6** | **Full-stack frontend is route-preserving (`website_plan.frontend`), not the F20 tab shell.** | Keeps declared page routes; the tab shell renders one tab per resource and drops routes (`website_plan/planner.py:215` documents this). | Route-preserving shell + scoped API client. |
| **A7** | **Approvals do not survive re-inspection.** `reconstruction_id` includes `inspection.started_at`, so a new inspection invalidates approvals. | Could surprise users; fixable only by weakening identity binding (not recommended) or by A5. | Fail closed; `--resume` documented as the way to re-run without re-inspecting. |
| **A8** | **CLI surface** (`--approvals`, `--demo`, `--resume`, `--interactive-approval`) and exit codes 0/2/3/4. | Touches `main.py`, which is not on the protected list but is user-facing. | As specified in §6.3. |

---

## 12. Test strategy

CI gates, in order. Every test is deterministic; network tests are marked slow.

### T0 — Semantic core (already green, must stay green)

`venv/Scripts/python.exe -m unittest test_site_semantics` — 86 tests, 1 pre-existing skip.
Regression: `test_site_spec test_website_plan test_website_inspired test_website_request` — 184 tests.

### T1 — Static equivalence (new, `tests/site_pipeline/test_static_equivalence.py`)

- A docs plan (fixture `f22_audit/python.org/plan/website_plan.json`) and a
  marketing plan run through `reconstruct_website` with a stubbed
  `generate_project`/`install_dependencies`/`build_frontend`/`verify_project`.
- Assert: identical call order and arguments to today's `build_website`; identical
  console line sequence; identical artifact filenames; `route == "static_reconstruction"`;
  `result.ok` mirrors the old `True`.
- Golden file captured from the current implementation **before** the delegation
  edit, committed with the test.

### T2 — Gate exhaustiveness (new, `tests/site_pipeline/test_gate_matrix.py`)

Table-driven over `architecture × decision_state × generation_route` (2 × 3 × 4),
injecting decisions via a stubbed `decide`:

- `needs_user_input` + any route → `allowed False`, `route ""`, reason present.
- `provisional` + any route → refused without `acknowledge_demo`; with it → static
  only, `demo True`, even if the decision claims `full_stack`.
- `frontend_only` + `full_stack_website` → `route_architecture_mismatch`.
- `full_stack` + `static_reconstruction` → `route_architecture_mismatch`.
- `decided` + `""` → refused; `decided` + unknown route → refused.
- `decided` + `frontend_only` + non-empty `backend_scope.resources` → refused.
- **Spy assertion:** in every refused/blocked case neither `generate_project`,
  `fullstack.run`, nor `contract_from_plan` was called, and no `output/<name>` exists.

### T3 — Adversarial routing (new, `tests/site_pipeline/test_adversarial.py`)

- Forged `decision.json` on disk: blocked state with `generation_route="static_reconstruction"` → revalidated, refused, no output.
- Forged `decision.json` with `architecture="full_stack"` but `required_capabilities=[]` and resources `["order"]` → scope recomputation fails → refused.
- `executable=True` on a blocked decision → `decision.blocked_executable` → refused.
- Unknown `decision_version` → refused.
- Route string casing/whitespace tricks (`"STATIC_RECONSTRUCTION"`, `" full_stack_website"`) → refused.
- Full-stack run with a deliberately failing generator → `FailedResult`; assert
  `website_inspired.generate.generate_project` was **not** imported/called and
  `output/` is absent (`test_no_silent_fallback`).
- Static run with a decision whose `architecture` is `full_stack` → refused (no downgrade either way).
- `test_fullstack_does_not_import_static_generator`: AST scan of
  `site_pipeline/fullstack/*` plus `sys.modules` check after a run.

### T4 — Approval security (new, `tests/site_pipeline/test_approvals.py`)

Reuse the B1.1 adversarial cases at the pipeline boundary:

- replay an approval issued for `rec-aaaa` against `rec-bbbb` on the **same host** →
  `approval.bind` refuses (`blocked.approval_rejected`), even though
  `Assumption.binds` alone would accept it (that is the point of §7.2).
- host-only approval while a `reconstruction_id` exists → refused.
- `explicit_approval: false` template as supplied → refused.
- cart approval granting `cap.payment_processing` → refused (statement/scope cross-check).
- cart approval listing `payment`/`account`/`audit_log` → refused (resource ownership).
- approval with `scope` that names no permitted capability → refused.
- approval for a *different* plan_id on the same host → refused.
- positive control: a correctly bound cart approval → `decided / full_stack`,
  resources exactly `["order","order_line"]`, writes exactly
  `["order.create","order_line.create"]`, and every other capability in
  `excluded_capabilities`.

### T5 — Category vs architecture (new, `tests/site_pipeline/test_category_matrix.py`)

4 categories × 2 architectures × 3 states:

- ecommerce + approved cart → `full_stack` + `ecommerce`.
- ecommerce + no approval → blocked + `ecommerce` (brief still classified; nothing generated).
- ecommerce + `--demo` → `provisional`/`frontend_only` + `ecommerce`.
- documentation/editorial/marketing (decided) → `frontend_only` + their category.
- documentation + approved account requirement → `full_stack` + `documentation`
  (proves category never decides architecture).
- Assert the brief's `category` is byte-identical whether the route is static or
  blocked (category is not recomputed by the gate).

### T6 — BackendSpec (new, `tests/site_pipeline/test_backendspec.py`)

- resources == decision scope; operations == declared writes; every resource has a
  valid name and ≥1 field; `MAX_RESOURCES` respected.
- a plan resource outside the scope is dropped **and recorded**, never generated.
- unknown field types from the adapter stay dropped (they never enter the spec).
- rendered Django apps expose exactly the authorised actions: AST/text assertion on
  `views.py` for a `create`-only resource (no `update`/`destroy`).
- the generic generator still produces full CRUD when called directly
  (`DomainTemplateGeneratorAgent().generate_backend`) — proving A4 kept it intact.

### T7 — End to end, URL → running application (new, `tests/site_pipeline/test_end_to_end.py`)

Two tiers:

*Plan-level (required in CI, no network):* take recorded inspection JSON, run
`build_spec → adapt → analyze → decide → gate → route`, then
`generate_project → install → build`, and assert the built `dist/` serves every
declared route (reuse `website_inspired.verify.verify_project` with a headless
browser, as F19–F23 already do).

*Loopback URL (slow, marked):* serve a small fixture site from `127.0.0.1` with
`http.server`, run the full URL path, and assert the inspection guard permits the
loopback target and the inspection limits are unchanged. If the SSRF guard refuses
loopback by policy, the test is recorded as skipped with that reason rather than
loosened.

*Full-stack (slow, marked):* from the approved-cart fixture: generate → `manage.py
test` (generated per-app tests) → `manage.py runserver` on an ephemeral port →
`SmokeTester.run` → frontend `npm install/build` → `verify_project`. Then assert:
the app starts, `GET /api/orders/` returns 200, `POST /api/orders/` creates, and
`PUT`/`DELETE` return 405 (scope enforced end to end).

### T8 — Determinism (new, `tests/site_pipeline/test_determinism.py`)

Run the analysis → decision → gate → BackendSpec chain twice on the same plan and
compare bytes: `semantics.json`, `decision.json`, `gate.json`, `backend_spec.json`.
No clock, no randomness, no model in this chain.

### T9 — Error contract (new, `tests/site_pipeline/test_results.py`)

Each code in §6.2 is produced by at least one scenario; every result serialises to
JSON, contains `status`, `code`, `route`, `generated`, `human_summary`; a blocked
result never contains an `output` path that exists.

---

## 13. Failure modes and risks

| Risk | Effect | Mitigation |
| --- | --- | --- |
| Semantic analysis raises on a previously working site | Users lose static generation for that site | Analysis is deterministic over a validated plan and covered by 86 tests; failure is a `FailedResult` with the analysis traceback path, not a crash; no fallback, by design. |
| Approval invalidated by re-inspection | User repeats work | `--resume`, `reconstruction_id` printed in the blocked result, `safe_next_steps` says not to re-inspect. A7/A5 if you want durability. |
| `ModelViewSet` overreach | Generated API exceeds the approved scope | `ScopedDomainGenerator` subclass + AST test (§12 T6). |
| Full-stack frontend drifts from routes | Declared pages disappear | Route-preserving shell (`website_plan.frontend`), verified by `check_project`-style route assertions. |
| Full-stack generation is much larger than a static site | Time/complexity | B2.2 ships backend + minimal create UI only; richer UI in B2.4. Gate refuses before any work when scope is thin. |
| `contract_from_plan` requires ≥1 resource and valid fields | Some approved scopes cannot produce a contract | BackendSpec validation fails early with a precise reason; no fallback; capability map guarantees resources exist for every authorising capability. |
| `MAX_RESOURCES=8`, `MAX_FIELDS=16` | Large scopes unsupported | BackendSpec reports the violation as `refused.scope_mismatch` before generation. |
| Console-line compatibility | Existing scripts parse output | Golden test T1 fixes the sequence; new lines are added only after the decision line. |
| Two sources of `project_type` (plan vs decision) | Conflicting planning metadata | Decision is authoritative; disagreement is recorded in `gate.json` and never silently resolved. |
| Artifact growth under `f23_audit/` | Disk usage | Same layout convention as today; `semantics/` is a handful of small JSON/MD files. |

---

## 14. Phased implementation sequence (after B2.1 approval)

**B2.2 — Pipeline extraction, gate, blocked contract, static equivalence.**
Create `site_pipeline/{__init__,pipeline,gate,route,result,approval,artifacts}.py`.
Move the body of `build_website` into `pipeline.reconstruct_website`; add the
delegation (A1); insert steps 3–7; implement `BlockedResult`/`RefusedResult`/
`FailedResult`; recompute scope resources at the gate; write `result.json/.md`.
*Exit:* T1, T2, T3, T9 green; static output byte-identical; full suite green.

**B2.3 — Approvals end to end.** `approval.bind`, `approval_requests` emission,
`--approvals`, `--resume`, `--demo`, `--interactive-approval`.
*Exit:* T4 green (including same-host replay); blocked result round-trips into a
`decided / full_stack` decision without re-inspection.

**B2.4 — BackendSpec and scoped backend.** `fullstack/backendspec.py`,
`fullstack/backend.py`, contract assembly, scoped views/urls, backend validation and
`manage.py test`.
*Exit:* T6 green; generated API exposes exactly `write_operations`; generic
generator unchanged when called directly.

**B2.5 — Full-stack frontend and end-to-end.** Route-preserving shell, scoped API
client, create forms, runtime smoke, browser verification.
*Exit:* T5, T7 (full-stack tier) green; no static fallback possible (T3).
 
**B2.6 — Category matrix, observability, documentation.** Final T5 sweep, result
schema docs, CLI help, `PHASE_B2_2_INTEGRATION_REPORT.md`.
*Exit:* all suites green; verdict on B3 readiness.

Each phase is independently revertible: B2.2 adds the package and one delegation;
nothing else in the protected surface changes.

---

## 15. Verdict

The integration is feasible without breaking any protected surface except the single
delegation in `core/orchestrator.py:276` (A1), and without modifying `site_semantics/`
(A5 optional). The gate already fails closed; this design makes it the only way from
a plan to a generator, keeps the static pipeline's observable behaviour, adds a
separate full-stack route with no fallback, and binds approvals to a reconstruction
identity stronger than a hostname.

**Nine decisions (A1–A8, plus the intentional behaviour change in §10.7) need your
approval before B2.2 begins.**

---

*No source files were modified in this phase. No packages were installed, no
migrations run, no Git state changed, no files deleted or restored.*
