# B2.5 — Repository Cleanup and Public Release Preparation

**Repository:** `AIagent`
**Branch / HEAD:** `main` / `566a6597876c956bff02a603a3a7ae2352dbb547` (unchanged before and after)
**Date:** 2026-12-05
**Status:** Cleanup performed and verified. **No file was staged, committed, pushed or deployed.**

---

## 1. Executive summary

| Metric | Before | After | Delta |
|---|---|---|---|
| Working-tree files (excl. `.git`) | 52,234 | 18,799 | **−33,435** |
| Working-tree size (excl. `.git`) | 1,269 MB | 346 MB | **−923 MB** |
| Generated `output/` | 610 MB / 37,494 files | 1 MB / 102 files | −609 MB |
| `node_modules` trees outside `venv` | 13 (603 MB) | 0 | −603 MB |
| NPM caches | 1 (`f23_audit/b222`, ~175 MB) | 0 | −175 MB |
| Tracked index entries | 29,956 | 29,956 | 0 (nothing staged) |
| Root test modules | 27 | 25 | −2 (both collected 0 tests) |
| Runnable tests | 880 | 880 | **0 coverage lost** |

Two things are **not** yet release-ready and are outside the scope of file deletion (no staging allowed): `.env` is tracked and contains two live provider keys, and `venv/` is tracked as 13,734 files. See §12.

---

## 2. Method and safety rails

1. Inspected Git state and the working tree before any change.
2. Encoded every deletion as an explicit, reviewable **rule** in a planner script, not as shell globs, and emitted `b25_manifest.txt` (166 paths) for review.
3. Checked the manifest for collateral damage *before* deleting: **0** `.md` files, **0** fixture JSONs (`website_plan.json`, `website_spec.json`, `inspection.json`, `decision.json`), and only 4 `.py` files (all proven non-tests or ad-hoc scripts).
4. Built a **verified backup** and reconciled it to an expected file count before deletion was allowed to proceed (guarded in the same command; it aborted on mismatch).
5. Deleted strictly from the manifest; re-measured afterwards.

Not used at any point: `git reset`, `git restore`, `git clean`, `git checkout`, `git switch`, `git stash`, `git add`, `git commit`, `git push`, or any deploy.

---

## 3. Initial inventory

Classification of the repository as found (all figures measured on this machine):

| Class | Content | Size / files | Disposition |
|---|---|---|---|
| **A. Production source** | `core/`, `agents/`, `fullstack/`, `site_inspection/`, `site_pipeline/`, `site_semantics/`, `site_spec/`, `website_inspired/`, `website_plan/`, `tools/`, `templates/`, `main.py`, `config.py` | ~350 files | **Retained, untouched** |
| **B. Tests + fixtures** | 27 root `test_*.py`, `b23*_fixtures.py`, `b235_fixture_site.py`, `b236_live.py`, `b236_fixture_inspection.py`, `*_tests/fixtures.py`, `f22_audit/**`, `f23_audit/*/plan|spec|*.json` | ~1,200 files | **Retained** (2 zero-test files removed) |
| **C. Documentation** | 27 root `*.md` reports + package READMEs/INTAKE.md | 27+ files | **Retained, untouched** |
| **D. Historical acceptance evidence** | `f17_audit`, `f18_audit`, `f20_audit`, `f21_audit`, `f22_audit`, `f23_audit`, `b24_audit`, `b235_audit`, `b236_audit`, `audit/`, `acceptance/`, `acceptance2/`, `remediation/`, `f19_browser/` | ~7,000 files | **Retained**; caches/builds/DBs inside them stripped |
| **E. Temporary artifacts** | 41 loose `*.pyc`, ~18 `__pycache__/`, 35 `*.sqlite3`/`*.db`, 45 `frontend/dist/` | ~140 paths | **Removed** |
| **F. Generated applications** | `output/**` (7 apps + 3 run dirs) | 610 MB / 37,494 files | **Removed except 2 representatives** |
| **G. Obsolete/duplicated tests** | `test_router.py` (0 tests), `test_f18_frontend_runtime.py` (0 bytes) | 2 files | **Removed** (§6) |
| **H. Unused scripts / dev leftovers** | `.smoke235b.py`, `.smoke235c.py`, 13 `node_modules`, 1 `npm-cache` | 4 scripts + 14 trees | **Removed** |
| **I. Build caches / dependency trees** | `node_modules/**`, `npm-cache/**`, `__pycache__/**`, `frontend/dist/**` | 603+175+7 MB | **Removed** |
| **J. Unknown/uncertain** | `acceptance/` vs `acceptance2/`, `b24_*.py` runners, `prompts/` (empty), `venv/` | see §11 | **Retained, documented** |

Notable finding: `.gitignore` was **completely empty**, which is why `venv/` (13,734 files), `output/` (11,673 entries) and `node_modules` had been committed.

---

## 4. Files and directories removed

166 paths, **1,098 MB**, encoded in `b25_manifest.txt` (kept in the repo as the deletion record).

*Measurement note:* sizes here are **summed file bytes**; `du` disk usage reports ~610 MB for the same `output/` trees. §1 and §3 use `du`, so the figures differ by measurement method, not content.

| Rule | Paths | Size |
|---|---|---|
| Generated applications in `output/` | 9 | 798.4 MB |
| Caches: `node_modules/`, `npm-cache/`, `__pycache__/` | 32 | 286.5 MB |
| Build output: `frontend/dist/` | 45 | 7.2 MB |
| Local databases: `*.sqlite3`, `*.db` | 35 | 4.3 MB |
| Loose `*.pyc` | 41 | 1.3 MB |
| Root scripts (non-test / empty) | 4 | ~0 MB |

**Generated applications removed** (all reproducible by re-running the pipeline):
`output/B235 Signal Desk`, `output/Longform and Co`, `output/Mallow`, `output/The Lantern Shelf`, `output/b235/`, `output/b236/` (5 apps, 7,669 files), `output/b24/` (15 apps incl. 8 `(pre-repair*)` duplicates, 15,790 files), `output/.locks`, `output/.staging`.

**Root scripts removed:**

| File | Why |
|---|---|
| `test_router.py` | Not a test: a bare `main()` that calls `AIClient.chat()` (paid API). Collected **0** tests; `python -m unittest test_router` reported “Ran 0 tests … OK” in every historical report. |
| `test_f18_frontend_runtime.py` | **0-byte** file. Collected 0 tests. |
| `.smoke235b.py`, `.smoke235c.py` | Ad-hoc hidden smoke scripts from B2.3.5 development; no importer, not documented. |

**Dependency/build artifacts removed:** 13 `node_modules` trees (603 MB), the 175 MB `f23_audit/b222/.../npm-cache`, 45 `frontend/dist` bundles, 35 SQLite files from audit runs, all `__pycache__`/`*.pyc` outside `venv`.

Every removed dependency tree sits next to a `package.json` + `package-lock.json`, so it is restorable with `npm ci`.

---

## 5. Files retained and why

| Retained | Why |
|---|---|
| All production source (class A) | The product itself. **Not modified.** |
| `f19_browser/` | Imported by production code: `site_inspection/runner.py`, `website_inspired/verify.py`. Not an audit leftover. |
| `f22_audit/**` (57 files) | Load-bearing fixtures: `test_b231_entities`, `test_b232_contract`, `website_plan_tests`, `test_site_pipeline` read `python.org` / `mozilla.org` plans and specs. |
| `f23_audit/*/website_plan.json`, `spec/`, `plan/`, verification JSON | Load-bearing fixtures for `test_site_pipeline`, `test_b235_intake`, `test_b235_acceptance`, `test_website_inspired`, `site_semantics_tests`. |
| `f17_audit/`, `f18_audit/`, `f20_audit/`, `f21_audit/`, `b24_audit/`, `b235_audit/`, `b236_audit/` | Historical acceptance evidence (JSON/Markdown/logs/screenshots). Their *caches, bundles and DBs* were removed; the evidence records were not. |
| `audit/`, `acceptance/`, `acceptance2/`, `remediation/` | Earlier-phase audit scripts and recorded results, tracked in Git, small (~10 MB total), unreferenced by tests. |
| `b233_fixtures.py`, `b234_fixtures.py`, `b235_fixtures.py`, `b235_fixture_site.py`, `b236_live.py`, `b236_fixture_inspection.py` | **Imported directly by retained tests** — required. |
| `b24_scenarios.py`, `b24_verify_app.py`, `b24_browser_check.py`, `b24_run_fixture.py`, `b24_fixture_site.py`, `b24_probe.py`, `b24_dup_probe.py`, `b24_live.py` | Reproduce the B2.4 evidence cited in `PHASE_B24_PRODUCT_ACCEPTANCE_REPORT.md`; kept so the report's unresolved limitations remain auditable. |
| `PHASE_B24_PRODUCT_ACCEPTANCE_REPORT.md` | Required by the brief. |
| 27 root `*.md` reports | Project history / phase record. No `.md` file was in the deletion manifest. |
| `output/B234 Order Desk` (56 files) | Representative **full-stack** example (Django + React, no `node_modules`, no `dist`). |
| `output/Northlight Trust` (46 files) | Representative **static-frontend** example, and it carries **uncommitted user edits** (`M` entries) that must not be lost. |
| `requirements.txt`, `package-lock.json` files, `venv/` | Reproducible environment. `venv/` was **not deleted** from disk; it is now git-ignored (§9). |
| `b25_manifest.txt`, `b25_after_metrics.txt` | This phase's verified deletion record and after-state snapshot. |

---

## 6. Tests removed, and why

| Module | Collected before | Collected after | Reason |
|---|---|---|---|
| `test_router.py` | 0 | — | Not a test (bare `main()` calling the paid AI API). Referencing it in a suite produces `ModuleNotFoundError` if removed and 0 tests if kept. |
| `test_f18_frontend_runtime.py` | 0 | — | Empty 0-byte file. |

**No test that asserted anything was removed.** Total collected tests went 892 → 892 (both removed files contributed 0); runnable (excluding the 12 `B236_LIVE`-gated live-crawl tests) is **880 before and 880 after**.

Note: historical reports (`F16_FINAL_REPORT.md`, `F18_TEST_REPORT.md`, `F20_SHELL_REPORT.md`, `REMEDIATION_REPORT.md`, `DOMAIN_*_REPORT.md`, `F21_*`) still list `test_router` in their command lines. Those commands now need that argument dropped. The reports were left as written because they are historical records.

---

## 7. Tests retained and their coverage

**Batch 1 — core regression (577 tests, exit 1, 4 skipped):**

| Module | Tests | Covers |
|---|---|---|
| `test_site_inspection` | 91 | URL inspection, limits, loopback policy, SSRF/private-IP refusal, degradation |
| `test_website_plan` | 95 | Plan validation and refusal |
| `test_site_semantics` | 86 | Semantic findings / requirements extraction |
| `test_site_spec` | 61 | `WebsiteSpec` build + validation |
| `test_site_pipeline` | 56 | Staged generation, atomic publication, gates |
| `test_website_generation` | 44 | Static frontend generation (temp dirs) |
| `test_f20_shell` | 31 | Frontend shell contract |
| `test_domain` | 28 | Domain/architecture contracts |
| `test_reliability` | 23 | Provider failures, retries |
| `test_website_inspired` | 22 | Brief → project generation |
| `test_smoke` | 17 | End-to-end wiring |
| `test_scaffold` | 14 | Project scaffolding |
| `test_website_request` | 9 | URL routing / no-CRUD fallback |

**Batch 2 — B2.3.x acceptance (303 tests, exit 0, 3 skipped):**

| Module | Tests | Covers |
|---|---|---|
| `test_b232_contract` | 82 | `ApplicationContract` validation, payload hashing, approvals |
| `test_b233_access` | 37 | Access control, tenant isolation |
| `test_b234_generation` | 37 | Backend/frontend generation decisions |
| `test_b233_operations` | 35 | Operation confirmation |
| `test_b231_entities` | 28 | Evidence → entity → plan |
| `test_b235_intake` | 20 | URL → application intake |
| `test_b233_approval_binding` | 19 | Approval/evidence integrity |
| `test_b233_migration` | 15 | Lifecycle transitions |
| `test_b236_functional` | 13 | Controlled fixture inspected + regenerated |
| `test_b235_acceptance` | 10 | Three architectures end-to-end |
| `test_b234_acceptance` | 7 | Generate, migrate, run, test an app |
| `test_b236_live` | 12 | Live public crawls — **gated** behind `B236_LIVE=1`, skipped by default |

---

## 8. Backup and verification

**Location:** `D:/Temp/b25/backups/b25-removed-20261206T012625Z.tar.gz` (4.1 MB, 1,979 entries)
**Checksum:** recorded in `D:/Temp/b25/backups/SHA256SUMS.txt` (`36bdb175…b3781083ab`)

Verification performed **before** deletion, in a guarded command that aborted on mismatch:

- Expected files under the manifest paths, with the same exclusions = **1,423**; tar listing = **1,423** → `expected_non_pyc=1423 actual=1423`.
- Spot extraction: `test_router.py` extracted and `diff`-compared to the original → `SPOT_CHECK=IDENTICAL`.
- Entry count includes directory entries (1,979 total).

**Excluded from the backup on purpose:** `node_modules/`, `npm-cache/` and `*.pyc` — third-party dependency trees, npm cache and compiled bytecode, all regenerable from `package.json`/`package-lock.json` and the checked-in source. Every one of the 41 `.pyc` files is reproducible from its `.py` source. **No source, fixture, test, document or evidence file was excluded.**

The backup contains **no secrets**: `.env` was never in the manifest.

---

## 9. `.gitignore` (was empty)

Replaced the empty file with rules covering: `__pycache__/`, `*.py[cod]`, `venv/`, `.venv/`, `node_modules/`, `frontend/dist/`, `npm-cache/`, `.env` + `.env.*` (with `!.env.example`), `*.sqlite3`, `*.db`, `/*.log`, `output/*` (with `!output/B234 Order Desk/` and `!output/Northlight Trust/`), editor/OS artifacts and `.freebuff/`.

Verified with `git check-ignore --no-index`:

| Path | Expected | Result |
|---|---|---|
| `.env`, `venv/Scripts/python.exe` | ignored | ✅ ignored |
| `output/b24/x.js`, `output/__pycache__/x.pyc` | ignored | ✅ ignored |
| `node_modules/x`, `npm-cache/*`, `test.sqlite3`, `run.log` | ignored | ✅ ignored |
| `output/B234 Order Desk/README.md` | trackable | ✅ trackable |
| `output/Northlight Trust/frontend/src/App.jsx` | trackable | ✅ trackable |
| `f22_audit/…/website_plan.json`, `f23_audit/books.toscrape.com/…` | trackable | ✅ trackable |
| `core/orchestrator.py`, `test_b235_acceptance.py`, `requirements.txt`, `.env.example` | trackable | ✅ trackable |

---

## 10. Test results: before and after

| Run | Tests | Result |
|---|---|---|
| **Before** — batch 1 (core) | ~577 | Completed; **exit status not trustworthy** (see below) |
| **Before** — batch 2 (B2.3.x) | ~303 | Completed; exit status not trustworthy |
| **After** — batch 1 (core, `test_router` removed from the command) | **577** | `FAILED (failures=1, skipped=4)` |
| **After** — batch 2 (B2.3.x acceptance) | **303** | `OK (skipped=3)`, exit 0 |
| **After** — total runnable | **880** | 1 failure, 7 skipped |

**Honest limitation on the baseline.** The pre-cleanup runs were captured with `… | tail -20`, so `$?` reflected `tail`, not `unittest`, and the summary lines were lost to later stdout. I therefore **cannot claim a verified green baseline**. The B2.5 claim rests on post-cleanup runs plus the causation analysis in §13, not on a comparison of two trustworthy green runs.

**Additional checks after cleanup (all passed):**

- `compileall` over every source package → exit 0.
- Import smoke: `core.orchestrator`, `core.website_request`, `fullstack`, `fullstack.from_url`, `fullstack.generation`, `site_pipeline`, `site_inspection`, `site_spec`, `website_plan`, `website_inspired`, `site_semantics`, `f19_browser.browser`, `tools.file_tool` → `ALL_IMPORTS_OK`.
- Entry points: `python main.py --help`, `python -m site_spec --help`, `python -m website_plan --help`, `python -m website_inspired --help` → all print usage, exit 0.
- No reference to any removed file in code: `test_router`, `test_f18_frontend_runtime`, `smoke235`, `output/b24`, `output/b236`, `output/b235` → no `.py` matches (only historical `.md` command lines).
- No fixture or document in the manifest: `.md` = 0, `website_plan.json`/`website_spec.json`/`inspection.json`/`decision.json` = 0.

---

## 11. Git status: before and after

| | Before | After |
|---|---|---|
| HEAD | `566a6597876c956bff02a603a3a7ae2352dbb547` | `566a6597876c956bff02a603a3a7ae2352dbb547` |
| Branch | `main` | `main` |
| Tracked index entries | 29,956 | 29,956 |
| **Staged** | **0** | **0** |
| Modified (` M`) | 45 | 49 |
| Deleted (` D`) | 11,637 | 11,657 |
| Untracked (`??`) | 288 | 72 |
| Porcelain total | 11,970 | 11,778 |

- **+20 new ` D` entries** appeared, all accounted for by the manifest: 17 `f18_audit/outputs/**` build/DB files, 1 `f19_browser/__pycache__/*.pyc`, and the 2 removed root test files.
- **+4 modified**: `.gitignore` (intentional, §9) plus tracked bytecode/cache files re-touched by test runs. Every pre-existing **user source edit** is still present and unmodified: `core/orchestrator.py`, `main.py`, `website_inspired/*`, `site_spec/*`, `website_plan/*`, `output/Northlight Trust/**`, `acceptance/*/core/*`.
- **−216 untracked** entries: removed junk plus newly ignored caches/output.
- The 11,637→11,657 deletion set is essentially the pre-existing 11,637 (already-missing generated apps) plus the 20 above.

The large `D` count is **pre-existing user state** (generated apps deleted from disk long before B2.5), not B2.5 work.

---

## 12. Release blockers and remaining uncertainty

### 12.1 Blockers that file deletion alone cannot fix

These need a commit/push, which B2.5 was forbidden to perform. **Nothing below was staged.**

1. **Tracked `.env` with live secrets.** `.env` is in the Git index and contains two provider keys (`GEMINI_API_KEY`, `GROQ_API_KEY` — names only; values were never read, printed or backed up). It is now git-ignored, but it remains in the index **and in history**. Before a public release the owner must `git rm --cached .env`, purge it from history (`git filter-repo` or BFG) and **rotate both keys**. Treat the keys as already compromised the moment the repo becomes public.
2. **`venv/` is tracked**: 13,734 files, 276 MB, in the index. It was deliberately **not deleted from disk** (it is the working environment). Intended index change: `git rm -r --cached venv`, already covered by `.gitignore`.
3. **`output/` tracks 11,673 entries** for apps that no longer exist (pre-existing). Committing the current deletions clears them.
4. **`.freebuff/project-id`** is tracked although its own `.freebuff/.gitignore` says not to commit it.
5. **`.env` is the only tracked secret file found.** No key material was observed in the audit JSON/Markdown evidence that was retained.

### 12.2 Remaining unnecessary or uncertain files

| Item | Size | Assessment |
|---|---|---|
| `acceptance/` vs `acceptance2/` | 98 + 317 files | Near-duplicate B1-era audit runs (same shopping/notes/inventory apps). **Uncertain which is authoritative**, so both were kept. Safe to drop one after the owner confirms. |
| `audit/`, `remediation/`, `f17_audit/`, `f18_audit/`, `f20_audit/` | 3 + 4 + 2 + 4 + 3 MB | Historical evidence, tracked, unreferenced by tests. Kept (cheap, and they document past limitations). |
| `f23_audit/b222/` | ~18 MB | B2.2.2 acceptance run; its 175 MB npm cache and 40 MB `node_modules` were removed, the JSON/screenshots evidence kept. |
| `b24_*.py` runners (8 files) | <100 KB | Unreferenced by tests but reproduce the B2.4 report's evidence. Kept on purpose. |
| `prompts/` | empty dir | Empty; Git does not track empty directories. Harmless. |
| 27 root `*.md` reports | ~600 KB | Discoverability would improve by moving them to `docs/reports/`, but that is a broad move touching tracked files. **Deliberately not done** (brief: no broad refactor). |
| `b25_manifest.txt`, `b25_after_metrics.txt` | <20 KB | Kept as this phase's evidence. Delete once the report is accepted. |

### 12.3 Test failures (both pre-existing, not cleanup-caused — see §13)

1. `test_website_request.OrchestratorRoutingTests.test_reconstruction_failure_does_not_fall_back_to_crud` — **fails in a full run, passes alone.**
2. `test_site_inspection.TestRunnerDegradation.test_deadline_stops_the_crawl` — **flaky** (failed twice, passed in the final run).

Both were left untouched: repairing them would mean editing tests to suit a refactor the owner has not committed, which the brief excludes and which would weaken the assertion.

---

## 13. Cleanup-related regressions: analysis

**No regression was attributable to the cleanup.** No code was modified except `.gitignore`; no source, fixture or document was deleted.

### 13.1 The 3 failures seen in the first post-cleanup batch

**a) `ERROR: test_router — ModuleNotFoundError`** — self-inflicted by the *test command*, not the repository: the command still named `test_router`, the file I had just removed as a 0-test script. Re-running the batch without that argument produced `Ran 577 tests`. Not a suite defect.

**b) `test_reconstruction_failure_does_not_fall_back_to_crud` — order/network dependent.**

- Passes when run alone: `Ran 1 test in 61.648s → OK` (61 s = a real network crawl).
- In a full batch it fails because earlier tests have already populated `f23_audit/dukadoll.com`, so the reconstruction blocks on a different rule (`R1_COMMERCE_TRANSACTION`) instead of `robots.txt`.
- It patches `website_inspired.generate.load_plan`, but the *user's uncommitted* `core/orchestrator.py` now routes `build_website` through `site_pipeline.reconstruct_website`, so the patch no longer governs the path. This mismatch is in uncommitted user code.
- The manifest contains **0** paths under `dukadoll`, and `site_inspection` source is unmodified.

**c) `test_deadline_stops_the_crawl` — timing flake.** Uses an in-test `FixtureServer` and a **1.0 s** deadline; on this host the landing page did not complete within it (`0 not greater than or equal to 1`). It **passed** in the final batch run, with no code change between runs — the definition of a flake. The other 90 tests in the same class, using the same fixture with normal deadlines, pass.

### 13.2 What was verified as unaffected

Generation, build and publication paths: `test_website_generation` (44), `test_website_inspired` (22, includes real `npm` builds), `test_b234_generation` (37), `test_b234_acceptance` (7, Django generate/migrate/test), `test_b235_acceptance` (10), `test_b236_functional` (13) — all green in the post-cleanup runs.

---

## 14. Verified facts vs assumptions

### Verified (measured on this machine)

- HEAD, branch and `staged=0` unchanged; no commit, push or deploy.
- 166 manifest paths removed, reconciled to the backup before deletion.
- Working tree 52,234 → 18,799 files; 1,269 MB → 346 MB.
- `output/` 610 MB → 1 MB, containing exactly `B234 Order Desk` and `Northlight Trust`.
- 0 `node_modules`, 0 `npm-cache`, 0 `__pycache__` outside `venv`.
- All load-bearing fixtures still present (`f22_audit` plans/specs, `f23_audit` plans, `b23*_fixtures.py`, `b236_live.py`).
- 880 runnable tests before and after; batch 2 green, batch 1 with the one documented failure.
- `.gitignore` behaviour confirmed per-path via `git check-ignore --no-index`.
- `.env` is tracked and names two provider keys (values never read).

### Assumptions / not verified

- The **baseline** was not a trustworthy green run (§10), so “nothing that used to pass now fails” is argued from causation (§13), not from two comparable runs.
- `node_modules`/`npm-cache`/`*.pyc` are regenerable from lockfiles and source — true by construction, but a full `npm ci`/rebuild of every deleted app was **not** re-run.
- `acceptance/` vs `acceptance2/` remaining duplication: I could not establish which is authoritative from any document or test reference.
- The two kept `output/` examples were inspected by file listing only — **not** built or served.
- No claim about what the generated apps looked like when running; nothing was deployed.

---

## 15. Recommended next steps (owner action, not performed)

1. Rotate `GEMINI_API_KEY` / `GROQ_API_KEY`, then `git rm --cached .env` and purge it from history.
2. `git rm -r --cached venv` and confirm `.gitignore` keeps it out.
3. Review and commit the 166-path deletion set together with the new `.gitignore`.
4. Decide on `acceptance/` vs `acceptance2/`, and whether to move root `*.md` reports into `docs/reports/`.
5. Update or retire `test_reconstruction_failure_does_not_fall_back_to_crud` (patch `site_pipeline`, or gate it like `test_b236_live`) once the uncommitted refactor is settled.

---

## 16. Artifacts produced

| Artifact | Purpose |
|---|---|
| `B25_REPOSITORY_CLEANUP_REPORT.md` | This report |
| `b25_manifest.txt` | Exact list of the 166 removed paths |
| `b25_after_metrics.txt` | Measured after-state snapshot |
| `D:/Temp/b25/backups/b25-removed-20261206T012625Z.tar.gz` + `SHA256SUMS.txt` | Verified backup of everything removed (except regenerable caches) |

**No commit, push or deployment was performed.**
