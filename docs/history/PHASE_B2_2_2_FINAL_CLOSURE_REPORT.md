# Phase B2.2.2 — Final Correctness and Safety Closure

**Verdict: READY WITH LIMITATIONS.** All five proven defects from the B2.2.1 audit are
closed and covered by tests that were executed in this phase. The remaining
limitations are stated in §10 and none of them weakens the no-clobber, approval
or containment guarantees that this phase promised.

Every number below comes from a command run on this machine; the acceptance
artifacts are retained under `f23_audit/b222/` and named in §8.

---

## 1. Preflight (captured before any edit)

| Item | Value |
| --- | --- |
| Branch | `main` |
| `HEAD` | `566a6597876c956bff02a603a3a7ae2352dbb547` (unchanged at the end) |
| `git status --porcelain` | 11,890 entries: 11,673 `D`, 21 `M`, 196 `??` |
| Staged | nothing |
| `output/` | `Mallow` only (a pre-existing project, untouched) |
| `f23_audit/` | `python.org`, `blog.python.org`, `books.toscrape.com`, `dukadoll.com`, `mozilla.org`, `docs.python.org` |
| Node / npm / Python | v22.18.0 / 10.9.3 / 3.11.5 |

Pre-existing changes identified and preserved, not touched: 11,673 tracked
deletions under `output/` and `acceptance/*`, 21 modified tracked files
(`main.py`, `core/orchestrator.py`, `website_inspired/*`, `test_website_inspired.py`,
tracked `__pycache__`), untracked `site_semantics/`, `core/website_request.py`,
`f23_audit/dukadoll.com/`, plus the B2.2 sources.

Note: `PHASE_B2_2_1_FINAL_SOURCE_AUDIT.md` does **not** exist in the repository —
that audit was delivered in the previous turn's message. This phase worked from
that report text; it did not invent or modify a file to stand in for it.

Source hashes before the edits (SHA-256, full values in §3):

```
7b182a92… main.py                     71a78fae… site_pipeline/pipeline.py
d5ac19bf… core/orchestrator.py        235535f7… site_pipeline/result.py
a8adaf06… site_pipeline/approval.py   3a906928… site_pipeline/artifacts.py
7b2bf39f… site_pipeline/config.py     abde3b91… website_plan/generate.py
fdc375a2… test_site_pipeline.py       (no safety.py existed)
```

---

## 2. Files modified and added

| Path | Kind | Change |
| --- | --- | --- |
| `site_pipeline/safety.py` | **new** | `TargetLock` (per-target OS advisory lock) and `publish_directory` (no-clobber publication) |
| `site_pipeline/approval.py` | rewritten | `ApprovalFile`, `read_approvals`, hash-enforcing `bind` |
| `site_pipeline/pipeline.py` | modified | approvals before analysis; unique staging; lock; no-clobber publish; screenshot containment; dependency detach |
| `site_pipeline/artifacts.py` | modified | `assert_target`, `ensure_dir`, containment for all delegated writers |
| `site_pipeline/result.py` | modified | new closed code `refused.output_locked` |
| `site_pipeline/config.py` | docstring | approvals are bound to a plan hash, so re-inspection invalidates them |
| `website_plan/generate.py` | modified | public `detach_node_modules` wrapper (one function, no behaviour change) |
| `test_site_pipeline.py` | modified | 25 new/updated tests (31 → 56) |
| `PHASE_B2_2_2_FINAL_CLOSURE_REPORT.md` | **new** | this report |

Not touched: `site_semantics/*`, `website_plan/*` other than the wrapper,
`website_inspired/*`, `core/*`, `main.py`, `site_inspection/*`, `agents/*`, all
`f*_audit` history, `output/Mallow`.

---

## 3. Implementation summary

### 3.1 HIGH-1 — approvals now reach the analysis

`pipeline.reconstruct_website` ran `analyze(plan)` (no ledger) and only afterwards
loaded and bound approvals, so `--approvals` could never authorise anything. The
order is now: plan → validate → **read + bind approvals** → `analyze(plan,
ledger=…, ledger_rejected=…)` → `validate_semantics` → `decide` → gate → brief.

```python
ledger, identity = approval_module.bind(approval_file, plan)
analysis = analyze(plan, ledger=ledger, ledger_rejected=approval_module.rejected(ledger))
```

Measured effect on the dukadoll fixture (persistent-cart approval):

| | before B2.2.2 | after |
| --- | --- | --- |
| `analysis["assumptions"]["approved"]` | `[]` | `['cap.persistent_cart']` |
| decision | `frontend_only` / `needs_user_input` | `full_stack` / `decided`, rule `R1_COMMERCE_TRANSACTION` |
| result | `blocked.needs_user_input` (exit 2) | `refused.full_stack_not_enabled` (exit 3) |

A valid approval therefore reaches the *existing* full-stack refusal instead of
being ignored, and the refusal still happens before any generator or backend
module exists. Nothing was added to `site_semantics`; the gate's six checks are
unchanged and still run in the same order.

`_interactive_consent` previously blocked a run whenever `consent is not True`,
which also blocked a *decided* run (where the prompt is not applicable). It now
blocks only on an explicit `False`.

### 3.2 MEDIUM-2 — the plan hash is enforced, not recorded

- Canonical hash: `json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` → SHA-256.
  **Everything in the plan document is included**; nothing is excluded. A
  WebsitePlan is a static artifact produced by inspection and adaptation — it
  carries no clock and no run-varying field, so no exclusion is warranted. The
  rule is documented in `approval.py:_canonical_plan_text`.
- Every approval entry must carry `plan_sha256` (64 lowercase hex). The hash is
  compared against the hash of the plan **being generated**, after the existing
  site binding.
- Missing, malformed and mismatched hashes are rejected with a specific message;
  nothing is migrated. `bind()` returns a ledger whose `.rejected` carries the
  reason, and the gate turns any rejected entry into `blocked.approval_rejected`.
- A hand-built `Assumption` object (no raw entry, therefore no hash) authorises
  nothing — tested.

### 3.3 MEDIUM-1 — staging isolation and exclusion

- Staging is now `output/.staging/<run_id>-<12 hex>` (fresh `uuid4` per run).
  No `rmtree` of a deterministic path happens any more, so one execution can
  never delete another's tree, and a run never deletes a directory it did not
  create.
- `TargetLock` takes an OS advisory lock on `output/.locks/<project>.lock`
  (`msvcrt.locking` on Windows, `fcntl.flock` elsewhere), non-blocking, held from
  before the target check until after publication, released in `finally`.
  The kernel drops the lock when the process dies — there is no PID file, no age
  heuristic and no lock stealing.
- A second publisher gets a deterministic `refused.output_locked` (exit 3) and
  creates no staging directory at all.

### 3.4 MEDIUM-1 — no-clobber publication

`publish_directory(staged, target)`:

1. `os.path.lexists(target)` — catches files, directories, symlinks **and
   dangling symlinks** (the old `Path.exists()` missed the last one);
2. `os.rename(staged, target)` — never `os.replace`, which would replace an empty
   directory on POSIX;
3. a conflict is reported as data (`PublishOutcome.conflict`) and mapped to
   `refused.output_exists`; any other OS error stays `failed.publication`.

**Exact guarantee, per platform:**

| Platform | Guarantee |
| --- | --- |
| Windows (this host) | `MoveFileEx` without `REPLACE_EXISTING` refuses *any* existing destination. The no-clobber guarantee is atomic and independent of the check. |
| POSIX | `rename(2)` refuses a non-empty directory and any non-directory, but **replaces an empty destination directory**. No portable atomic no-clobber directory rename exists (`renameat2(RENAME_NOREPLACE)` is Linux-only). On POSIX the guarantee is: the lock excludes every other pipeline publisher, the pre-check excludes everything that already exists, and a *foreign* process creating an **empty directory inside the check/rename window** could still be replaced. That residual case is documented in `safety.py`, not claimed away. |

Atomic visibility holds on both: the target appears as a complete tree or not at
all.

### 3.5 Audit artifact containment

- `artifacts.assert_target(audit_dir, name)` resolves the target (following
  links) and raises `ArtifactError` outside the root; `_write_text`/`write_json`
  use it.
- The three delegated writers now validate **every filename they cause to be
  written** before delegating: `PLAN_FILES`, `SEMANTICS_FILES`, `BRIEF_FILES`
  (9 names). The delegated modules are unchanged.
- Screenshots: `artifacts.ensure_dir(audit_dir, "screenshots")` validates and
  creates the directory (refusing a link that escapes) and is what the pipeline
  passes to `verify_project`, so screenshot writes are covered by the same policy.
- Resume behaviour is unchanged: rewriting `website_plan.json` in place is
  legitimate and still works.

### 3.6 Published dependency independence

`verify_project` needs the linked `node_modules` (it serves the built bundle), so
the link is removed immediately **before** publication and **after** verification
(`detach_node_modules`, a thin public wrapper over the existing, store-safe
detach). The published tree therefore contains `frontend/package.json`,
`frontend/package-lock.json`, the sources and `frontend/dist/`, and no reference
to `f19_browser.staging`'s shared store.

---

## 4. Test commands and actual results

| # | Command | Result |
| --- | --- | --- |
| 1 | `venv/Scripts/python.exe -m unittest -b -v test_site_pipeline` | **56 tests, OK (skipped=2)** — the two `SITE_PIPELINE_SLOW` tests |
| 2 | `SITE_PIPELINE_SLOW=1 … -m unittest -b -v test_site_pipeline` | **56 tests, OK (no skips)** in 144.5 s (build + browser + dependency independence) |
| 3 | `… -m unittest -b test_site_semantics` | **86 tests, OK (skipped=1)** — unchanged baseline |
| 4 | `… -m unittest -b test_site_spec test_website_plan test_website_inspired test_website_request` | **184 tests, OK** in 81.4 s — unchanged baseline |
| 5 | `… -m unittest -b -v <the four correction classes>` | **24 tests, OK** in 3.4 s — log: `f23_audit/b222/tests/correction-tests.log` |
| 6 | `… -m unittest test_site_inspection.TestRunnerDegradation.test_deadline_stops_the_crawl` | **FAILED** — pre-existing, unrelated, reported not counted (§10) |

All runs used `PYTHONDONTWRITEBYTECODE=1`. The browser tier was run once, not
repeatedly.

### 4.1 Approval and hash-binding evidence (test names, all passing)

| Scenario | Test | Observed |
| --- | --- | --- |
| No approval on commerce | `test_no_approval_on_a_commerce_plan_is_blocked` | `blocked.needs_user_input`, exit 2, nothing published |
| Valid, bound, correct-hash approval | `test_valid_bound_approval_reaches_the_full_stack_refusal` | decision `full_stack`, rule `R1_COMMERCE_TRANSACTION`, `refused.full_stack_not_enabled`, exit 3, `approval_requests.json` approved=1 rejected=0 |
| Missing hash | `test_missing_plan_hash_is_rejected` | `blocked.approval_rejected`, message names `plan_sha256` |
| Malformed hash | `test_malformed_plan_hash_is_rejected` | `blocked.approval_rejected` |
| Same host, different page set (route renamed) | `test_approval_for_another_plan_of_the_same_host_is_rejected` | both plans validate; hashes differ; `blocked.approval_rejected` with "bound to plan" |
| Another host, correct hash | `test_approval_for_another_host_is_rejected_even_with_the_right_hash` | `blocked.approval_rejected`, "not this reference" |
| Resource outside capability ownership | `test_approval_cannot_name_a_resource_its_capability_does_not_own` | `blocked.approval_rejected`, names `customer` |
| Hand-built ledger object | `test_a_hand_built_ledger_is_not_an_approval` | accepted set empty, reason mentions `plan_sha256` |
| Same unchanged plan + valid approval | `test_valid_approval_on_an_unchanged_read_only_plan_still_publishes` | `ok`, published, approved=1 rejected=0 |
| Existing read-only fixtures | `StaticFixtureTests`, `BlockedFixtureTests`, `FullStackRefusalTests` | unchanged results |

### 4.2 No-clobber evidence

| Target state | Test | Observed |
| --- | --- | --- |
| Non-empty directory | `test_existing_project_is_never_overwritten` | `refused.output_exists`; sentinel byte-identical |
| **Empty** directory | `test_existing_empty_directory_is_not_replaced` | `refused.output_exists`; still empty |
| Existing file | `test_existing_file_is_not_replaced` | `refused.output_exists`; content `original` |
| Link to a directory (junction on this host) | `test_link_to_a_directory_is_not_replaced` | `refused.output_exists`; link still resolves outside, sentinel unchanged |
| Dangling link | `test_dangling_link_is_not_replaced` | `refused.output_exists`; link still present and still dangling |
| Target created between check and rename | `test_target_created_between_check_and_publication_is_not_replaced` | `refused.output_exists`; the raced directory stays empty |
| Two concurrent publishers | `test_two_processes_publish_at_most_one_project` | exactly one `ok.published`; the other `refused.output_locked` or `refused.output_exists`; one consistent project; staging empty |

Note on links: creating a *file* symlink needs `SeCreateSymbolicLinkPrivilege`,
which this host does not grant (`WinError 1314`). The escape and no-clobber cases
are therefore exercised with **real Windows junctions** (reparse points created
without privilege) instead of skipping.

### 4.3 Artifact-containment evidence

| Check | Test | Observed |
| --- | --- | --- |
| Traversal on named writers | `test_every_named_writer_refuses_traversal` | `../`, `../../`, `sub/../../`, and an absolute path all raise `ArtifactError`; nothing created outside |
| Every delegated filename is validated | `test_every_delegated_writer_checks_every_name_it_writes` | `write_plan` checks 3 names, `write_semantics` 4, `write_brief` 2, in order; a refused name aborts the write |
| Link inside the audit root cannot escape | `test_a_link_inside_the_audit_root_cannot_escape` | `vendor/website_plan.json` through a junction raises; outside dir untouched |
| Screenshot directory cannot escape | `test_screenshot_directory_cannot_escape` | `ensure_dir` raises; outside dir empty |
| Legitimate screenshot directory | `test_ensure_dir_creates_a_contained_directory` | created inside the audit root |

### 4.4 Concurrency evidence (retained run, not only the unit test)

`f23_audit/b222/20261126T123048Z-concurrency/` — two independent processes, same
fixture, same target, generation deliberately held 2 s so the windows overlap:

```json
{"processes": [
   {"status": "ok",      "code": "ok.published",        "project_path": "…/output/Northlight Trust"},
   {"status": "refused", "code": "refused.output_locked","project_path": ""}],
 "output": {"published": ["Northlight Trust"], "staging_residue": [],
            "index_html": true, "site_js": true, "has_backend": false, "file_count": 47}}
```

Neither process removed the other's staging tree (no residue at all), exactly one
published, the loser returned a deterministic conflict code, and the published
tree is internally consistent.

### 4.5 Dependency-independence evidence

`f23_audit/b222/20261126T123115Z-independence/` — the published
`output/Northlight Trust/frontend` copied out, with a fresh npm cache and
`F19_WORK_ROOT` pointing at a path that does not exist:

```json
{"install": {"returncode": 0}, "build": {"returncode": 0},
 "dist_index_after_build": true, "node_modules_created_locally": true,
 "f19_work_root_consulted_or_created": false,
 "published_tree_has_node_modules": false}
```

Full logs: `install.log`, `build.log`, `independence.json`. The slow-tier test
`test_published_project_has_no_link_to_the_shared_store` asserts the same
invariant in CI form.

---

## 5. Retained acceptance runs (B2.2.2 evidence)

| Fixture | Audit directory | Result | Files | Build | Browser verification | Pages | Published |
| --- | --- | --- | --- | --- | --- | --- | --- |
| python.org | `f23_audit/b222/20261126T123014Z-python.org` | `ok` / `ok.published` / 0 | 41 | rc 0, 1.5 s | **36 passed, 5 skipped, 0 failed** | 4 | `output/Northlight Trust` |
| blog.python.org | `f23_audit/b222/20261126T123014Z-blog.python.org` | `ok` / `ok.published` / 0 | 48 | rc 0, 1.8 s | **50 passed, 3 skipped, 0 failed** | 11 | `output/Longform and Co` |

Each directory contains `website_plan.json`, `plan_validation.json`,
`semantics.json`, `decision.json`, `gate.json`, `website_brief.json`,
`verification.json`, `verification.md`, `result.json`, `result.md`,
`screenshots/`, and `run_manifest.json` (source revision
`566a6597876c956bff02a603a3a7ae2352dbb547`, start/finish timestamps, checks,
counts, published path).

Skip reasons, verbatim from the retained `verification.json`:

- python.org (5): `catalogue lists every title` — this site has no catalogue;
  `product cards open a detail page` — this site has no product detail page;
  `archive lists its own stories` — this site has no editorial listing;
  `story renders as an article` — this site is not editorial;
  `documentation sidebar navigates` — this site is not documentation.
- blog.python.org (3): `catalogue lists every title`, `product cards open a detail page`,
  `documentation sidebar navigates` (same reasons).

The older `f23_audit/python.org/verification.json` and
`f23_audit/blog.python.org/verification.json` were **not** reused as evidence:
they are dated 2026-11-16/17 (before B2.2) and report 33/2 and 48/2.

---

## 6. Before/after hashes

| File | Before | After |
| --- | --- | --- |
| `site_pipeline/safety.py` | — | `70075b29beeb33df2481bdff179b202c7654be09c4b91f7e665785192596b962` |
| `site_pipeline/approval.py` | `a8adaf06b4cff96945d7a044c3cc6aab1c39f1e70393c15b4973cd4e669a9b8d` | `1229dde69040e61d0887ee0cd17e8c743a65f1e425b56fa1296b4782267335f5` |
| `site_pipeline/artifacts.py` | `3a9069288aa43cebe62f53eed0b4d00a267f7a31fe0ed130dd9306fdb77bdbf5` | `1304f4e19b2b3335e60847daddd9fb760c64c7cd8a595c185bdfe3e83e1c6b0c` |
| `site_pipeline/pipeline.py` | `71a78faea51edc23c90505eadb7504b41fe7796058eacad53639f4a06bdd982f` | `d0dc1481ec5d8f4e851ca2e3475e424140beaff405dd26264f3572859ea20e9c` |
| `site_pipeline/result.py` | `235535f714b010c79ebc597f96fdf7f8be9061d14b02681a8370e0bc8d751333` | `90dff719e2ee4c9dab9b03888e5a62d69dad382d5213c796a5cddb4fa7f5e6ae` |
| `site_pipeline/config.py` | `7b2bf39fdad734f97773d82010be2b23a8faafbdfc60a05ed8e32e04325aedf1` | `c158382cceace924493d66d85ac5c4e1fdaa0dad8f6d1ee377d40428fc424168` |
| `website_plan/generate.py` | `abde3b91c58438a90f2bf41d678a27e0cb50218773116a8fbe98b4ad168d7d17` | `97159bf6a1468328fd3dfd2d645c8966dc6e712c5efd1cc8cd1e3a960f1d5666` |
| `test_site_pipeline.py` | `fdc375a27c4060d51f8cfef7ba1598076b788017733c3abd5d8b409d0abded64` | `02aa036ed2fbf06e1b110c2abf6c324405e7b25f6c0726a461e9f2029535d7ac` |
| `main.py`, `core/orchestrator.py`, `site_pipeline/{__init__,cli,gate}.py` | — | **unchanged** (`7b182a92…`, `d5ac19bf…`, `87aa2b98…`, `1fde1bdd…`, `6a733953…`) |

---

## 7. Final Git status

```
branch   main
HEAD     566a6597876c956bff02a603a3a7ae2352dbb547   (unchanged)
staged   (nothing)

porcelain 11,881 entries: 11,637 D, 34 M, 210 ??
(preflight: 11,890 entries — 11,673 D, 21 M, 196 ??)
```

The delta comes from the required acceptance run publishing into
`output/Northlight Trust`, a path that is tracked at `HEAD` and whose files were
already deleted on disk before this phase started. Measured for that path after
the run: **12 `M`, 10 `??`, 2,277 `D`**. Because 36 tracked paths previously
counted as `D` now exist again, the totals move as: `D` 11,673 → 11,637 (−36),
`M` 21 → 34 (+13), `??` 196 → 210 (+14), net −9 entries. The node_modules tree
stays absent, which is why most of that project's 2,277 paths are still `D`.

The old tree remains readable from `HEAD`; nothing was restored, reset, checked
out or cleaned, and no file that existed on disk at preflight was deleted or
modified.

New untracked entries from this phase: `site_pipeline/safety.py` (inside the
already-untracked `site_pipeline/`), `f23_audit/b222/` (acceptance artifacts),
`output/Longform and Co/`, the 10 new files under `output/Northlight Trust/`,
`PHASE_B2_2_2_FINAL_CLOSURE_REPORT.md`, and one
`__pycache__/test_site_pipeline.cpython-311.pyc`.

`output/Mallow` was not touched (it is untracked and was the only project present
at preflight). `output/.staging/` is empty;
`output/.locks/` holds two zero-byte, unlocked lock files (metadata, by design —
lock files are never deleted, because deleting them would reintroduce the race).

**No `git commit`, `reset`, `restore`, `clean`, `stash`, `checkout` or branch
switch was performed at any point in this phase.**

---

## 8. Retained artifacts

```
f23_audit/b222/20261126T123014Z-python.org/        full pipeline audit + verification.json + screenshots/
f23_audit/b222/20261126T123014Z-blog.python.org/   full pipeline audit + verification.json + screenshots/
f23_audit/b222/20261126T123048Z-concurrency/       process-0.json, process-1.json, concurrency.json
f23_audit/b222/20261126T123115Z-independence/      install.log, build.log, independence.json, frontend/
f23_audit/b222/tests/correction-tests.log          24 focused correction tests, verbose
```

---

## 9. Behaviour changes that callers may notice

1. `approval.bind` now takes an `ApprovalFile` (from `read_approvals`) rather than
   a bare ledger; passing a bare ledger is still accepted but rejects every entry,
   because no entry can then prove its plan hash. `load_ledger` remains for
   callers that do not bind a plan.
2. A publication race now returns `refused.output_exists` instead of
   `failed.publication`; `refused.output_locked` is new. Both are in the closed
   `CODES` set and exit 3.
3. A run now needs write access to `<output_root>/.locks/`.
4. `--interactive-approval` no longer blocks a decision that did not ask for input.

---

## 10. Unresolved limitations

1. **POSIX empty-directory window.** `rename(2)` replaces an empty destination
   directory and no portable atomic no-clobber directory rename exists. On POSIX
   the guarantee is: lock-serialised among pipeline executions plus a pre-check
   against everything that exists; a foreign empty-directory creation inside the
   window could be replaced. Windows (this host) has the full atomic guarantee.
   Not exercisable on this machine.
2. **Locks are advisory and local.** They exclude cooperating pipeline processes
   on one machine and output root. A non-pipeline writer of the same directory, or
   a network filesystem whose lock daemon is not running, is not excluded.
3. **Lock acquisition is fail-fast.** A second run refuses (`refused.output_locked`)
   instead of waiting for the first to finish; there is no retry/queue.
4. **Lock files persist.** `output/.locks/*.lock` stay on disk (0 bytes, unlocked).
   Stale locks are impossible by construction, but the files are not tidied.
5. **The plan hash covers the whole document.** Moving the plan file or
   re-inspecting changes `source.*` and therefore the hash, requiring re-approval.
   That is intended (an approval names one exact plan), and it is why `--resume`
   exists.
6. **Interactive approval can only decline.** It prints the grant and requires
   `APPROVE <id>`, but it cannot manufacture an approval entry that was not
   supplied with a bound hash; a blocked decision stays blocked. Unchanged from
   B2.2 by design.
7. **Unreachable result codes remain declared**: `blocked.missing_access_model`,
   `blocked.missing_approved_schema`, `blocked.plan_hash_required`,
   `refused.schema_invalid`, `refused.stale_plan` — they belong to the disabled
   full-stack path.
8. **File-level symlink privileges.** `SeCreateSymbolicLinkPrivilege` is absent on
   this host, so symlink-specific cases use junctions; the shared guard
   (`assert_target`) is the same code path and is tested for every writer name.
9. **Pre-existing crawler failure**:
   `test_site_inspection.TestRunnerDegradation.test_deadline_stops_the_crawl`
   still fails (`0 not greater than or equal to 1`). Source untouched, failing
   before and after this phase; not counted as a pass and not "fixed" by loosening
   the assertion.
10. **Full-stack remains disabled.** No Django/DRF, models, migrations, APIs, auth
    or `site_pipeline/fullstack/`. D1–D7 from B2.1.2/B2.1.3 remain open.

---

## 11. Final decision

| Area | Verdict |
| --- | --- |
| 1. Static generation | **READY** — 2 fixtures publish, build and pass browser verification with retained evidence; 56/56 pipeline tests pass including the slow tier |
| 2. Approval and decision flow | **READY** — approvals reach `analyze`, are hash- and site-bound, reject fail-closed, and a valid approval lands on the full-stack refusal instead of being ignored |
| 3. Publication and concurrency safety | **READY WITH LIMITATIONS** — atomic visibility and no-clobber are proven on Windows for files, directories (empty and not), links and dangling links; concurrent runs are excluded and one loser refuses deterministically; POSIX keeps the documented empty-directory window (§10.1) |
| 4. Audit artifact security | **READY** — all nine delegated filenames, both direct writers, and the screenshot directory are validated against the resolved audit root; traversal and link escapes are refused |
| 5. Published project independence | **READY** — the published tree has no `node_modules` link; `npm install` + `npm run build` succeed from its own manifest with a fresh cache and no shared store |
| 6. Legacy generic planner compatibility | **READY** — `main.py` and `core/orchestrator.py` unchanged this phase; 184 regression tests pass; bool contract and exit codes unchanged |
| 7. Full-stack readiness | **BLOCKED (by design)** — `refused.full_stack_not_enabled`, no backend generator path, D1–D7 undecided |

**Overall: READY WITH LIMITATIONS**, with the limitations enumerated above and none
of them contradicting a guarantee this phase made.
