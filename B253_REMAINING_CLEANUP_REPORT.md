# B2.5.3 Remaining Repository Cleanup Report

Date: 2026-12-06
Scope: finish the public-release cleanup of `https://github.com/AmirHossein2020/AIagent` locally.
Nothing was committed, pushed, force-pushed, deployed or history-rewritten.

## 1. Actual GitHub state (verified, not assumed)

| Item | Value |
| --- | --- |
| `origin/main` (queried with `git ls-remote`) | `911b355b1dbf931fdb7a31400c3268d7d0ea4756` |
| Local `HEAD` | `5350ee5b` (0 ahead / 9 behind `origin/main`) |
| Files tracked on `origin/main` | 5,133 |
| Files tracked in the local index after this cleanup | 309 (310 with this report) |

The remote already contains the owner's nine cleanup commits (`911b355b`), which removed
`venv/`, `__pycache__/`, `.freebuff/`, `.env`, `b25_manifest.txt`, `b25_after_metrics.txt`
and both `output/` examples. All verification below was therefore done against
`origin/main`, not against the stale local commit, and every staged deletion was checked
to be absent from the GitHub tree.

## 2. What was removed from the index

Measured with `git diff --cached --stat origin/main`.

| Kind | Count |
| --- | --- |
| Deletions staged against `origin/main` | 4,828 files / 649,722 deleted lines |
| Renames (reports moved to `docs/history/`) | 28 (`R100`, content identical) |
| Additions | 4 (`README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `.env.example`) |
| Modifications | 1 (`.gitignore`) |
| Ignored-but-tracked files remaining | 0 (was 72 `__pycache__/*.pyc`) |

Removal was driven by explicit path manifests, never by globs:
`/d/Temp/b253/f22_del.txt` (49 paths) and `/d/Temp/b253/f23_del.txt` (271 paths).

- Generated evidence trees untracked and pruned from disk: `audit`, `acceptance`,
  `acceptance2`, `remediation`, `f17_audit`, `f18_audit`, `f20_audit`, `f21_audit`,
  `b24_audit`, `b235_audit`, `b236_audit`, non-fixture parts of `f22_audit`/`f23_audit`,
  `output/`, root `__pycache__/`, `.freebuff/`.
- `f19_browser/__pycache__` and `f19_browser/logs` removed; the `f19_browser` code,
  `artifacts/` and `results/` fixtures were kept.
- `venv/` (13,734 entries) and `.env` were removed from the index with `git rm --cached`
  and are still present on disk. Tracked count for both is now 0.
- 72 tracked `__pycache__/*.pyc` files still covered by ignore rules were untracked in
  this session and deleted from disk.
- Obsolete `b25_manifest.txt` and `b25_after_metrics.txt` deleted.
- 85 stale untracked `site_inspection_artifacts/127.0.0.1-*` directories pruned;
  `site_inspection_artifacts/site/` kept.
- 28 historical root reports moved to `docs/history/` with `git mv` (all `R100`).

## 3. Fixtures and evidence deliberately kept

- `f22_audit/{mozilla.org,python.org}/plan/*`
- `f23_audit/books.toscrape.com/plan/*`
- `f23_audit/blog.python.org/{website_plan,plan_validation,planner_input,verification}.*`
- `f23_audit/docs.python.org/tutorial/{website_plan,plan_validation,planner_input,verification}.*`
- `f23_audit/python.org/verification.{json,md}`
- `f23_audit/dukadoll.com/*` inspection, semantics, plan, spec, result, decision artifacts
- `site_inspection_artifacts/site/{inspection.json,inspection.md}`
- `f19_browser/*.py`, `artifacts/`, `results/`
- Fixture modules at root: `b233_fixtures.py`, `b234_fixtures.py`, `b235_fixtures.py`,
  `b235_fixture_site.py`, `b236_fixture_inspection.py`, `b236_live.py`
- All 25 `test_*.py` modules and the package test directories (`site_inspection_tests/`,
  `site_spec_tests/`, `website_plan_tests/`, `site_semantics_tests/`) are untouched.

Note: running the suites rewrites `f23_audit/dukadoll.com/*`. The committed versions were
restored from `origin/main` blobs after every test run, so the index still carries the
committed fixture content.

## 4. Ignore-rule coverage (verified with `git check-ignore -v`)

| Pattern | Target | Result |
| --- | --- | --- |
| `venv/` | local virtualenv (kept on disk, untracked) | ignored |
| `.env` | local secrets (kept on disk, untracked) | ignored |
| `.env.*` + `!.env.example` | `.env.example` still trackable | not ignored |
| `__pycache__/`, `*.pyc` | bytecode caches | ignored |
| `output/*` + negations | generated output trees | ignored |
| `site_inspection_artifacts/*` + `!site_inspection_artifacts/site/` | generated inspection dirs ignored, committed fixture kept | as intended |
| `f19_browser/logs/` | browser run logs | ignored |
| `.freebuff/` | tool state | ignored |
| `*.sqlite3`, `/*.log`, `node_modules/`, `frontend/dist/`, `npm-cache/`, editor/OS files | assorted junk | ignored |

`git ls-files -ci --exclude-standard` returns **0**: no tracked file matches an ignore rule.

## 5. Secrets found in Git history (values never printed)

| Path | Commits | Status |
| --- | --- | --- |
| `.env` | `05ae1741`, `fa480f03`, `2accd815`, `e371408b`; deleted in `f2d622ac` | still in history |
| `acceptance2/{inventory,notes,pipeline,shopping,todo}/.env` | added in `37d5d666` | still in history |

Key names present: `GEMINI_API_KEY`, `GROQ_API_KEY`. No values are reproduced here.
Removing them from history needs a backup, `git filter-repo`/BFG and a force-push, which
**requires explicit owner approval**, and both keys should be treated as exposed and
rotated by the owner. Neither was done.

## 6. Verification actually run

| Check | Result |
| --- | --- |
| `compileall` over `agents core site_inspection site_spec website_plan website_inspired main.py` | exit 0 |
| Import of `main`, `site_inspection.runner`, `site_spec`, `website_plan`, `website_inspired`, `core.orchestrator` | OK |
| `python main.py --help` | exit 0 |
| `-m site_spec / website_plan / website_inspired / site_inspection --help` | all exit 0 |
| Batch 2 (11 `test_b2*` modules) | exit 0, no failures |
| Batch 1 (13 modules, 571 tests) | 1 failure, `skipped=6` (see below) |
| `test_website_inspired` + `test_site_pipeline` on restored fixtures | `OK (skipped=2)`, 78 tests |
| The single failing test run alone | `OK` in 42 s |

The one Batch 1 failure is `test_website_request.OrchestratorRoutingTests.
test_reconstruction_failure_does_not_fall_back_to_crud`. It asserts that the dukadoll
reconstruction path reports "blocked by robots.txt"; in a full suite the dukadoll artifact
directory has already been regenerated by earlier tests, and the path then stops earlier at
`blocked.needs_user_input` (`cap.order_creation`, `cap.persistent_cart`). Run alone against
the committed fixture it passes. Two earlier errors in the first Batch 1 run came from
fixture files an over-aggressive prune had removed (`f23_audit/blog.python.org/
verification.json`, `f23_audit/docs.python.org/tutorial/website_plan.json`); those fixtures
were restored from the backup and `origin/main`, after which no other failure or error
remained.

## 7. Final state

| Metric | Value |
| --- | --- |
| Tracked files (index) | 310 (309 + this report) |
| Worktree files excluding `venv/` and `.git/` | 313 |
| Worktree size excluding `venv/` and `.git/` | 9 MB |
| `venv/` tracked | 0 |
| `.env` tracked | 0 |
| Ignored-but-tracked | 0 |
| Untracked non-ignored files | 0 |

Staged against `origin/main`: 5 additions (this report included), 1 modification
(`.gitignore`), 28 renames, 4,828 deletions (18,676 `.pyc`/generated entries removed from
the index). `venv/` and `.env` remain on disk, still ignored and untracked.

## 8. What was not done

- No commit, no push, no force-push, no deployment. The index changes are staged only.
- Git history was not rewritten, so the `.env` blobs listed in section 5 remain reachable.
- No LICENSE was chosen.
- `b24_*.py` helper scripts were kept (small, not imported by tests); they reference the
  now-absent `output/b24` tree, which is documented here as a known loose end.
