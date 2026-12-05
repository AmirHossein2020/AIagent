# URL intake (B2.3.5)

Two functions join the website pipeline to the contract layer. Neither invents an
architecture, records an approval, or writes a second specification.

```python
from fullstack.from_url import url_to_application

result = url_to_application(
    "https://example.com/",          # or plan_path="recorded/website_plan.json"
    "audit/my-run",                  # the contract directory (created)
    "output/My App",                 # target; refused if it exists
    facts=owner_facts,               # access, ownership, roles, workflows, added columns
    observations=confirmed_operations,
    owner_approvals=approvals,       # supplied by the owner; validated by the approval API
)
```

## Stages

| Stage | Owner of the decision |
| --- | --- |
| inspection / plan | `website_inspired.generate.load_plan` (the pipeline's own Phase 1–4) |
| analysis + architecture | `site_semantics.analyze` / `site_semantics.architecture.decide` |
| draft | `fullstack.draft.draft_contract` (weak: no operations, access `none`) |
| rung 3 → 4 | `fullstack.operations.record_confirmation` (the status is derived) |
| preview | `fullstack.lifecycle.render_preview` (`approval_requests.json`) |
| approval | `fullstack.lifecycle.record_approvals` (validates, never grants) |
| seal | `fullstack.lifecycle.finalize` |
| generation | `fullstack.generation.generate` (re-verifies the seal) |

A `frontend_only` decision returns `refused.route_architecture_mismatch` with
`route: static_reconstruction` and writes no contract. A `needs_user_input`
decision returns `blocked.needs_user_input` with the analysis' capabilities and
unknowns. Only `full_stack` drafts.

## Owner facts

```json
{
  "facts_version": "1.0",
  "resources": {
    "post": {
      "access": {"read": "authenticated", "create": "authenticated",
                 "update": "owner", "delete": "none", "transition": "staff"},
      "ownership": {"kind": "tenant_owner", "field": "owner", "tenant_field": "tenant"},
      "lifecycle": {"status_states": ["draft", "published"], "initial": "draft"},
      "identity": {"label": "Post", "natural_key": ["tenant", "title"]},
      "fields": [{"name": "status", "type": "str", "required": true,
                  "provenance": {"basis": "inferred", "confidence": 0.9, "note": "..."}}]
    }
  },
  "roles": [{"id": "editor", "name": "Editor", "anonymous": false, "principal": "staff",
             "grants": [{"resource": "post", "operations": ["read", "transition"], "scope": "all"}]}],
  "workflows": [{"id": "wf.publish", "name": "Publish", "resource": "post", "actor": "editor",
                 "trigger": "manual", "required_approval_types": ["workflow"],
                 "preconditions": [], "transitions": [{"name": "publish", "from": "draft",
                 "to": "published", "guard": "", "effects": ["update_status"],
                 "idempotency": false, "irreversible": true, "defaulted": false}],
                 "invariants": []}]
}
```

A fact cannot name a resource the plan did not observe (`intake.unknown_resource`),
cannot add an unknown key, and cannot declare access to an operation without an
access mode (`intake.operation_access_undeclared`).

## Confirmed operations

```json
{"operation_id": "post.create",
 "observation": {"mode": "sandbox", "origin": "http://127.0.0.1:8123",
                 "started_at": "...", "request": {"method": "POST", "path": "/api/posts/", "fields": ["title"]},
                 "response": {"status": 201, "location": "", "excerpt": ""},
                 "expected_effects": ["create_record"],
                 "observed_effects": [{"kind": "create_record", "path": "/api/posts/", "identifier": "1", "detail": ""}],
                 "auth_required": "required", "confidence": 0.95, ...}}
```

`mode` is `fixture`, `sandbox` (the only mount on which a write may run) or
`live_readonly` (reads only). A `read` needs no effect; every write verb needs a
confirmed record. Entities the plan declined at rung 2 are materialised as
resources only from these confirmations
(`fullstack.intake.materialize_observed_resources`).

## The controlled fixture

`b235_fixture_site.ControlledPostSite` is a local application with sessions, two
tenants, SQLite rows and a guarded `draft → published` transition. Its *plan* is
recorded (`b235_fixtures.functional_plan`) because the inspection guard refuses
loopback URLs by design; the observations that justify its operations are made
against the running fixture over HTTP, never fabricated.

Tests:

```bash
python -m unittest test_b235_intake                 # 20 fast tests
python -m unittest test_b235_acceptance             # 10 tests, includes a live generated run
B235_FRONTEND=1 python -m unittest test_b235_acceptance   # adds the frontend build
```
