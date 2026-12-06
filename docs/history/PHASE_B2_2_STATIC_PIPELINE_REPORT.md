# Phase B2.2 — Static Pipeline Integration and Acceptance

**Verdict: READY (static route only).** The URL-driven reconstruction path now runs
plan → semantics → decision → approval/gate → brief → staged generation → build →
browser verification → atomic publication, with a structured result contract and a
closed route table that refuses full-stack generation by name.

Every number in this report comes from a command that was executed on this machine
in this phase. Nothing here is a syntax-only claim.

---

## 1. What was implemented

### 1.1 New package `site_pipeline/`

| Module | Public contract | Notes |
| --- | --- | --- |
| `__init__.py` | `ReconstructionConfig`, `ReconstructionResult`, `reconstruct_website` | package surface only |
| `config.py` | `ReconstructionConfig(output_dir, plan_path=None, max_pages=8, max_depth=1, inspection_timeout=180.0, approvals_path=None, allow_demo=False, resume=False, interactive_approval=False, verify=True, build=True, output_root="output")`; `from_options(options, output_dir)` | frozen dataclass; audit dir and output root are separate roots |
| `cli.py` | `USAGE`, `Options`, `Command`, `parse_argv(argv)` | flags may appear anywhere; flags are never part of the prompt; usage errors never raise |
| `result.py` | `ReconstructionResult(status, code, …)`, `CODES`, `EXIT_CODES` | closed code set; `status`/`code` consistency enforced in `__post_init__`; exit 0/2/3/4 |
| `approval.py` | `plan_sha256(plan)`, `identity_of(plan)`, `load_ledger(path)`, `bind(ledger, plan)`, `rejected(ledger)`; `ApprovalBindingError` | re-uses `site_semantics.assumptions`; never widens a capability or a resource |
| `gate.py` | `authorize(decision, analysis, plan, ledger=None, *, acknowledge_demo=False) -> GateResult`; `unowned_scope_resources(decision, required)` | fixed check order; no fallback route |
| `artifacts.py` | `write_plan`, `write_semantics`, `write_brief`, `write_gate`, `write_approval_requests`, `write_result`, `write_json`, `write_text`; `ArtifactError` | every writer proves its target is inside the audit directory |
| `pipeline.py` | `reconstruct_website(request, *, config, log=None) -> ReconstructionResult` | never raises for user/environment failure; staging always discarded |

### 1.2 Gate order (the only authorisation boundary)

1. `validate_decision(decision, analysis, plan)` → `refused.decision_invalid`
   (a forged blocked decision with a route never executes).
2. Any rejected approval entry → `blocked.approval_rejected`.
3. `site_semantics.architecture.generation_gate` → `blocked.needs_user_input` /
   `blocked.provisional_unacknowledged` / `refused.unknown_route`.
4. `architecture == "full_stack"` or route `full_stack_website` →
   **`refused.full_stack_not_enabled`** (B2.2 scope lock), before any generator
   is imported.
5. `unowned_scope_resources` non-empty → `refused.capability_without_resources`.
6. a static decision carrying resources or write operations → `refused.scope_mismatch`.

### 1.3 Result codes and exit codes

`ok.published` → 0; usage error → 1; `blocked.*` → 2; `refused.*` → 3; `failed.*` → 4.
The full closed set is `site_pipeline/result.py:CODES`; `ReconstructionResult`
refuses an unknown code or a status/code mismatch at construction.

### 1.4 Publication and output safety

- target directory computed before generation; if it exists →
  `refused.output_exists`, nothing is generated, nothing is touched;
- generation happens in `output/.staging/<reconstruction_id>/`;
- publish is one `os.replace(staged_project, output/<project>)`, with a second
  existence check immediately before the rename (`failed.publication`);
- `output/.staging/<id>` is removed in a `finally` block on every path;
- audit artifacts are written only through `site_pipeline/artifacts.py`, which
  refuses a path outside the audit directory.

### 1.5 Changed existing files

| File | Change | Size |
| --- | --- | --- |
| `main.py` | rewritten `main()`: parse flags → route → propagate the result's exit code; non-URL prompts keep the generic planner with the exact prompt | 21 → 45 lines |
| `core/orchestrator.py` | **only** `build_website` body replaced by delegation to `site_pipeline.reconstruct_website`, returning `result.ok` | 446 → 471 lines (body 6,278 B → 870 B) |

Note on the diff: `HEAD` predates the URL path entirely (it contains no
`build_website` and no URL routing in `build_project`), so `git diff HEAD` for
`core/orchestrator.py` shows only the **+25 added lines** of the delegation. The
6,278 B → 870 B reduction is measured against the working tree as it stood at the
start of B2.2, which is where the earlier phase's inline implementation lived.

No other source file was touched. `site_semantics/`, `site_spec/`, `website_plan/`,
`website_inspired/`, `agents/`, `core/domain.py`, `core/website_request.py` carry no
modification from this phase; `site_semantics/` and `core/website_request.py` were
already untracked (added by earlier, uncommitted phases) and remain exactly as they
were.

---

## 2. Acceptance tests actually executed

### 2.1 Automated suite

| Command | Result |
| --- | --- |
| `venv/Scripts/python.exe -m unittest test_site_pipeline` (fast tier) | **31 tests, OK (1 skipped)** — the skip is the build/browser tier |
| `SITE_PIPELINE_SLOW=1 venv/Scripts/python.exe -m unittest test_site_pipeline` | **31 tests, OK (no skips)** — 307.7 s |
| `venv/Scripts/python.exe -m unittest test_site_semantics` | **86 tests, OK (skipped=1)** — unchanged baseline |
| `venv/Scripts/python.exe -m unittest test_site_spec test_website_plan test_website_inspired test_website_request` | **184 tests, OK** — unchanged baseline |

`test_site_pipeline.py` covers:

- **A static fixtures** — `f22_audit/python.org/plan/website_plan.json`,
  `f23_audit/blog.python.org/website_plan.json`: status `ok`, exit 0, project
  published, `frontend/index.html` present, **no `backend/` directory**, routes equal
  the brief's route map, all six audit artifacts present, `result.json` agrees with
  the returned result.
- **B blocked fixtures** — `books.toscrape.com`, `dukadoll.com`:
  `blocked.needs_user_input`, exit 2, empty `project_path`, **no published project,
  empty staging**.
- **C full-stack refusal** — `f22_audit/mozilla.org`: `refused.full_stack_not_enabled`,
  exit 3, no output root created, `site_pipeline.fullstack` has no module spec, a
  valid full-stack decision is refused, and the Mozilla scope `["website"]` is
  reported as unowned by `unowned_scope_resources`.
- **D CLI** — flags anywhere; flags stripped from the prompt
  (`["--demo","https://www.python.org"]` → URL prompt); unknown flag → usage error
  with the prompt preserved; `--help`; URL request reaches the pipeline and its exit
  code is propagated (3 for a refusal); a non-URL prompt reaches
  `Orchestrator.build_project` with the exact string; usage error exits 1 without
  running anything.
- **E output safety** — pre-existing project: `refused.output_exists`, sentinel file
  byte-identical, staging empty; forced generation failure: `failed.generation`,
  staging discarded, nothing published; audit writer refuses `../escaped.json`;
  `--resume` without a plan: `failed.resume_without_plan`.
- **gate matrix** — decided/allowed; forged blocked decision refused; provisional
  blocked without acknowledgement and allowed with it; foreign approval →
  `blocked.approval_rejected`; full-stack decision refused.
- **bool projection** — `Orchestrator.build_project` returns `False` for blocked,
  refused and failed, `True` for ok, and never calls the pipeline for a non-URL
  prompt.
- **canonical hash** — key order independent, content sensitive.

### 2.2 Runtime acceptance evidence (build + browser, executed)

Both static fixtures were run end-to-end with `build=True, verify=True`:

| Fixture | Result | Routes | Generated files | Build | Browser verification | Bundle |
| --- | --- | --- | --- | --- | --- | --- |
| `python.org` (`rec-e475dc0d5c66`) | `ok` / `ok.published` / 0 | 4 (`/`, `/programmes/`, `/about/`, `/contact/`) | 41 | returncode 0, 3.5 s | **36 passed, 5 skipped, ok** — 4 pages | `dist/index.html` + 2 assets |
| `blog.python.org` (`rec-77331b04e433`) | `ok` / `ok.published` / 0 | 11 | 48 | returncode 0, 3.5 s | **50 passed, 3 skipped, ok** — 11 pages | `dist/index.html` + 2 assets |

Browser checks that passed include: `all declared routes rendered`,
`route <r> renders <page>` for every route, `shared layout renders`,
`header navigation works`, `navigation link <r>` for each nav destination,
`no broken internal links`, `no browser console errors`,
`no runtime request reaches the reference site`, `unknown route`,
`mobile layout has no horizontal overflow`, `mobile menu opens/navigates and closes`,
`tablet layout has no horizontal overflow`, `brand is rendered`,
`design tokens are the ones the brief derived`.

Blocked/refused acceptance run (same script, one process):

| Fixture | Result | Exit | Project published | Staging left |
| --- | --- | --- | --- | --- |
| `books.toscrape.com` | `blocked.needs_user_input` | 2 | none | none |
| `dukadoll.com` | `blocked.needs_user_input` | 2 | none | none |
| `mozilla.org` | `refused.full_stack_not_enabled` | 3 | none | none |

`backend dirs anywhere: []` — the acceptance run produced no backend directory
anywhere under the output root.

### 2.3 Checks that failed or could not run

- `test_site_inspection.TestRunnerDegradation.test_deadline_stops_the_crawl` fails
  (`len(result.pages) == 0`). It fails identically in isolation, imports only
  `site_inspection` (source unmodified — `git status` shows no change there), and is
  a wall-clock/deadline test against a local fixture server. It is **pre-existing and
  unrelated** to B2.2; it is reported here, not counted as a pass.
- Nothing else failed. No test was skipped for a reason other than the explicit
  `SITE_PIPELINE_SLOW` gate in the fast tier.

---

## 3. Before/after source inventory

Scope: first-party Python files, excluding `venv/`, `output/`, `f*_audit/`,
`acceptance*/`, `audit/`, `remediation/`, `site_*_tests/`, `website_plan_tests/`,
`.git/`, `.freebuff/`.

| Measure | Before (HEAD `566a659`) | After | Delta |
| --- | --- | --- | --- |
| Tracked `.py` files in scope | 123 | 123 | 0 |
| Files created by this phase | 0 | 9 | +9 |
| Untracked `.py` in scope (incl. earlier phases) | 15 | 24 | +9 |
| Working-tree `.py` in scope | 138 | 147 | +9 |
| `site_pipeline/` modules | 0 | 8 | +8 |
| New test modules | 0 | 1 (`test_site_pipeline.py`) | +1 |

New files:

```
site_pipeline/__init__.py
site_pipeline/approval.py
site_pipeline/artifacts.py
site_pipeline/cli.py
site_pipeline/config.py
site_pipeline/gate.py
site_pipeline/pipeline.py
site_pipeline/result.py
test_site_pipeline.py
```

## 4. Changed-file inventory

| Path | Kind | Lines |
| --- | --- | --- |
| `main.py` | modified | 21 → 45 |
| `core/orchestrator.py` | modified (`build_website` body only) | 446 → 471 |
| `site_pipeline/*.py` | new | 8 files |
| `test_site_pipeline.py` | new | 1 file |
| `PHASE_B2_2_STATIC_PIPELINE_REPORT.md` | new (this report) | — |

`git diff --stat` for the two modified tracked files:
`core/orchestrator.py | 25 +++++++++`, `main.py | 40 ++++++++++++++++--------`
(57 insertions, 8 deletions relative to `HEAD`, which predates the URL path).

## 5. Git status comparison

| Measure | At the start of B2.2 | At the end | Note |
| --- | --- | --- | --- |
| `HEAD` | `566a6597876c956bff02a603a3a7ae2352dbb547` | identical | no commit, reset, restore, clean or history rewrite |
| Dirty entries (`git status --porcelain \| wc -l`) | 11,884 | 11,890 | +6 |
| Tracked modifications relevant to this phase | — | `main.py`, `core/orchestrator.py` | the two files listed in §1.5 |

The +6 entries are: `?? site_pipeline/`, `?? test_site_pipeline.py`,
`?? PHASE_B2_2_STATIC_PIPELINE_REPORT.md`, `?? __pycache__/main.cpython-311.pyc`,
`?? __pycache__/test_site_pipeline.cpython-311.pyc`, and one further generated
`__pycache__` entry. The
pre-existing dirty state (11,884 entries: `output/*` deletions,
`acceptance/*/core/orchestrator.py` copies, `__pycache__` churn) is untouched.

## 6. Security and output invariants — how each is enforced

| Invariant | Enforcement | Evidence |
| --- | --- | --- |
| URL/SSRF protections stay active | inspection still runs through `site_inspection.limits.InspectionLimits` defaults (`allow_loopback=False`); the pipeline adds no fetch of its own | no change to `site_inspection/`; offline fixtures use `plan_path` |
| Approvals explicit and scope-bound | `site_semantics.assumptions._validate_entry` + `approval.bind` re-binding to the plan's identities | foreign approval → `blocked.approval_rejected` (test) |
| Invalid/missing/mismatched approvals fail closed | gate step 2 | same test |
| Blocked/refused runs publish nothing | gate runs before brief/staging | `assert_no_project_published` in every negative test |
| Audit artifacts only in the audit dir | `artifacts._inside` check | `test_audit_artifacts_are_confined` |
| Isolated staging | `output/.staging/<reconstruction_id>` | all runs assert empty staging afterwards |
| Atomic publish, never overwrite | existence check + `os.replace` | `test_existing_project_is_never_overwritten` |
| Failed generation leaves no partial project | staging removed in `finally` | `test_failed_generation_discards_staging` |
| Static content is not backend evidence | brief/site data are content; no API, no persistence; `check_project` rejects `fetch(`/`XMLHttpRequest` | both fixtures built and verified with no network client |

---

## 7. Known limitations and unresolved full-stack decisions

**Limitations of this phase**

1. Full-stack generation is disabled: `full_stack_website` and any `full_stack`
   decision return `refused.full_stack_not_enabled`, exit 3. There is no
   `site_pipeline/fullstack/` package, no `OperationPolicy`, no Django models,
   serializers, views, migrations or database schema. The B2.1.3 policy document
   remains a design artifact and is not imported anywhere.
2. Because full-stack is refused at the gate, the codes that depend on it —
   `blocked.missing_access_model`, `blocked.missing_approved_schema`,
   `blocked.plan_hash_required`, `refused.schema_invalid`, `refused.stale_plan` — are
   declared in the closed result set but are **unreachable in B2.2**. They are not
   exercised by any test in this phase.
3. `approval_requests.json` is written from an actual supplied ledger; no schema
   proposal is generated (that belongs to the full-stack phase).
4. Interactive approval prints the full grant and requires `APPROVE <id>`, but the
   blocked decision it targets is a full-stack one, so in practice it ends in
   `blocked.approval_rejected` rather than generation. It is implemented and
   reachable, not a generation path.
5. `verify_project` needs Chromium and the build tier needs Node; the fast tier skips
   both. Both were run successfully here (Node v22.18.0, npm 10.9.3).
6. `os.replace` is same-volume only. Staging lives under `output/`, so this holds for
   the default root; a custom `output_root` on another drive would end in
   `failed.publication`.
7. A plan loaded from disk is validated before use, but the `website_spec.json`
   provenance is not present, so per-field provenance (L1 in B2.1.2) stays
   unavailable in the offline path.

**Unresolved full-stack decisions (unchanged from B2.1.2/B2.1.3 — block B2.3/B2.4, not B2.2)**

- **D1 — access model for writes**: generated `GET /api/session/` + CSRF bootstrap,
  token auth, or no write API. Until decided, any write scope is blocked.
- **D2 — `cap.inventory_management` owns no resource**, so Mozilla's `["website"]`
  scope is refused (`refused.capability_without_resources`); fixing it is a
  `site_semantics` mapping change, not a pipeline bypass.
- **D3 — forbidden resources**: `payment`/`password` are rejected by
  `core/domain.validate_resources` unless the request text contains the word; decide
  on an approved-capability exception or keep payment unsupported.
- **D4 — `account`** needs an auth flow; blocked with the rest until D1.
- **D5 — public read exposure**: `public_read_only` exposes every row; the approved
  access block stays the owner's decision.
- **D6 — relation leakage**: a public resource with an FK to a non-public resource
  needs a schema-level rule before any read API is generated.
- **D7 — plan-only runs** have no `website_spec.json`, so no field can be declared
  `public`; a derivable public API therefore cannot exist yet.

## 8. What was not done

- No commit, reset, restore, clean, stash or history rewrite. `HEAD` is unchanged.
- No change to `site_spec/`, `website_plan/`, `website_inspired/`, `site_semantics/`,
  `agents/`, `core/domain.py`, `core/website_request.py`.
- No backend generation of any kind, and no `site_pipeline/fullstack/policy.py`.
- The pre-existing `test_site_inspection` deadline failure (§2.3) was not "fixed",
  because it is outside this phase's scope and fails on unmodified code.
