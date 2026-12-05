# Full-Stack generation (B2.3.4)

One entry point, one input, one output.

```python
from fullstack.generation import generate

result = generate("path/to/sealed/audit", "output/My App")
```

`generate` refuses unless the directory holds a **sealed** `contract_version 1.1`
contract whose approvals, evidence sidecar, payload hash and lifecycle state all
still verify. It then emits a Django + React project, runs it, migrates it and
publishes it atomically. There is no second way in: every emitter takes
`GenerationInput`, a frozen projection that only `prepare()` constructs.

## Pipeline

| Step | Module | What it decides |
| --- | --- | --- |
| Gate | `input.prepare` | version, seal, hashes, approval coverage, evidence pins, generation consistency |
| API projection | `api.build_endpoints` | exactly the declared `<resource>.<verb>` operations |
| Backend | `backend.py` | models, migrations, serializers, views, urls, admin, tests |
| Services | `service_layer.py` | authorization, workflows, transactional services |
| OpenAPI | `openapi.py` | 3.1 document from the same endpoint list |
| Client | `client.py` | `src/api/client.ts`, the only fetch call site |
| Frontend | `frontend.py` | one page per readable resource, only approved actions |
| Assembly | `assemble.py` | unique staging, Django check/migrate, atomic publish |
| Routing | `route.py` | a full-stack decision reaches generation only with a sealed contract |

## Refusals you should expect

- `refused.lifecycle_invalid` — not finalized and sealed.
- `refused.stale_plan` — payload, approvals or evidence changed after sealing.
- `blocked.approval_rejected` — an operation is unapproved, unconfirmed or unpinned.
- `refused.schema_invalid` — contract 1.0, or an unsupported feature.
- `refused.schema_conflict` — the contract validates but cannot be generated:
  unsupported transition effect, missing `status` column, tenant-public read,
  unresolved relation, or an object verb without `read`.

Generation never overwrites an existing directory, never publishes a project that
failed `manage.py check` / `makemigrations --check` / `migrate`, and never runs a
migration against a configured database (only a temporary one).

## Generated project

```
backend/    Django 5.1 + DRF, session auth, CSRF, tenant-scoped querysets
frontend/   React 18 + Vite 5 + TypeScript, buildable with npm
openapi/    openapi.json, same endpoints as the backend
README.md   setup, migrations, run instructions
.env.example
```

Backend defaults: session authentication, `IsAuthenticated` unless a read is
explicitly `public`, deny-by-default resource policy, owner/tenant assigned from
the session user, bounded pagination (max 100), one error envelope
`{"error": {"code", "message", "details"}}`.

Frontend rules: all requests go through `src/api/client.ts` (session credentials,
CSRF header, typed models, normalised `ApiError`); a create form exists only for
an approved `create`, an edit form only for an approved `update`, and one button
per declared transition.

## Tests

```bash
python -m unittest test_b234_generation      # 29 fast tests: gate, artefacts, safety
python -m unittest test_b234_acceptance      # generates, migrates, runs, live HTTP
B234_FRONTEND=1 python -m unittest test_b234_acceptance.test_the_frontend_builds  # npm build
```

The acceptance fixture is `b234_fixtures.py`: one tenant boundary, one relation,
create/read/update, one staff transition, and a rejected cross-tenant write.
