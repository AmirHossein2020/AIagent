# F18 Implementation Report

## Goal

F17 audited six domains through the full pipeline and recorded what the generated
applications could not do. F18 turns those findings into code: the generators now
emit a React frontend that is driven by one field contract, a Django backend whose
serializers, models and migrations agree, and a validation layer that fails when a
page, a field or a control is missing instead of after a manual browser session.

The audit itself lives in `f18_audit/`: five deterministic domains generated through
the same generators the pipeline uses, plus two fresh real-LLM applications.

## Defects fixed

### Frontend: one field contract instead of hand-written controls

| Before | After |
| --- | --- |
| Each form, item editor and relation input was written separately, so a field rendered one way when creating and another way when editing | `frontend/src/fieldSchema.js` carries every field once (`name`, `type`, `label`, `required`, `choices`, `relation`, `relatedTo`, `default`); `frontend/src/fields.jsx` renders every control from it |
| Foreign keys and many-to-many relations were typed in as raw ids | `frontend/src/relationStore.js` loads options from the related resource's own list endpoint and renders a `<select>` / checkbox list of labels, keyed by `recordIdentity.js` |
| Numeric and boolean inputs wrote raw strings (or `undefined`) into state | `fieldValues.js` owns the conversion: `Number(text)` for integers, the unrounded digits for decimals, `raw === true` for booleans, `toApiDateTime` for datetimes |
| Lists rendered `items.map`, so a large result set was unusable | `List` components report loading/error state (`resourceStatus.js`) and paginate the incoming records |
| `App.jsx` was generated free-hand and could render one page behind an `active` state that no control ever changed | `app_reaches_every_page()` in `core/orchestrator.py` rejects such a shell and substitutes the deterministic tabbed shell; a hand-written shell that renders every page at once is kept |

Supporting modules: `frontend_runtime.py` (`crud.js` controller with server order,
record identity, `app_source` shell generation), `frontend_fields_runtime.js`
sources for `fieldSchema`, `fields.jsx`, `fieldValues.js`, `relationStore.js`,
`resourceStatus.js`.

### API client

- `targetOf(idOrRecord, payload)` in `api.js`: `update*`/`delete*` accept a record or a
  plain id. Passing the row object used to send `PATCH /api/x/[object Object]/` and
  fail with a 404 that the UI reported as a generic error.
- Field-scoped error messages (`fieldErrors`) so a rejected value appears under its
  own input; the global `role="alert"` is kept for request-level failures.

### Backend: choices and typed values

- A field with `choices` now produces `choices=...` on both the model field and the
  serializer field, and `IntegerField` choices get integer keys. String keys made
  every POST fail validation even though the value came from the generated form.
- The generated Django `TestCase` posts a value that is actually in `choices`, and
  migrations keep the same list, so `migrate` and the tests agree.

### Pipeline robustness

- `agents/validator.py`: dependency installs get `INSTALL_TIMEOUT` (900 s) and
  `npm install --no-audit --no-fund --prefer-offline`; a cold install used to be
  killed at 180 s and reported as a generated-code failure. Command output is decoded
  through `_as_text`, so bytes from a Windows subprocess no longer break formatting.
- `core/providers/groq_provider.py`: `max_tokens` raised to 8192 and a
  `finish_reason == "length"` response is retried instead of being parsed as
  truncated JSON.
- `agents/manager.py`: the plan retry loop is bounded by `attempts`, and only the
  final attempt rewrites the plan — a truncated provider response no longer consumes
  the repair budget meant for the plan.
- `core/orchestrator.py`: the App shell check above, applied inside the frontend
  stage so a wrong shell never reaches the build.

### Validation

`agents/domain_validator.py` now checks the artefacts the new generators produce:

- every contract field must be declared as a whole `name: "<field>"` entry in
  `fieldSchema.js` (a substring test let `unit_price` satisfy `price`),
- generated forms must render the shared `FieldControl` with `FIELDS.<resource>`,
- no `onChange` handler may ignore its event,
- a form must not set `setSaving(true)` before its required-field validation,
- a row component must not read a field the backend does not declare.

## Reproducing

```bash
# deterministic domains, source only (no npm install)
cd f18_audit/outputs/<domain> && ../../../venv/Scripts/python.exe ../../../f18_audit/run_domain.py <domain>

# real-LLM applications (needs the provider API key in .env)
venv/Scripts/python.exe audit/run_llm.py project
venv/Scripts/python.exe audit/run_llm.py learning
```

`f18_audit/run_domain.py` writes `scenario_trace.json` and `generation.ok` next to the
generated project; `audit/run_llm.py` writes `llm_trace.json` with the planner output,
the architecture, `pipeline_success` and the elapsed time.

## Files

New: `agents/frontend_runtime.py`, `agents/frontend_fields_runtime.py`,
`f18_audit/` (harness, tests, traces, logs).

Changed: `agents/domain_generator.py`, `agents/domain_validator.py`,
`agents/frontend_generator.py`, `agents/manager.py`, `agents/validator.py`,
`core/orchestrator.py`, `core/providers/groq_provider.py`.

Nothing was committed; the working tree holds the change set.
