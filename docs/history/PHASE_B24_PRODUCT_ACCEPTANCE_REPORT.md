# Phase B2.4 — Product Acceptance Report

Date: 2026-12-05
Project: AIagent (website URL → independent React + Django application)
Phase: B2.4 — product acceptance testing
Status: **COMPLETE WITH DOCUMENTED LIMITATIONS**

---

## 1. Scope and baseline

| Item | Value |
| --- | --- |
| Branch | `main` |
| HEAD | `566a6597876c956bff02a603a3a7ae2352dbb547` |
| Staging / commits / pushes | none |
| Production deployment | none |
| Backup | `D:/Temp/b24/backups/source-2026-12-02.tar.gz` (2,355 files, sha256 `668bcb30410ba20659bdd3c7ed03ab9925025841548566c99db2b4a1216c6aa9`) |
| Runtime | Windows 11, Python 3.11 (`venv/Scripts/python.exe`), Node via `npm.CMD`, Chrome channel Playwright |

The worktree already contained ~11,959 porcelain entries before this phase; that baseline was not altered.

Two kinds of input were tested and are reported separately:

- **Live public sites (A, B, C)** — fetched over the public internet, 8 pages each, no fixture involvement.
- **Controlled fixtures (D–G)** — local HTTP sites with real forms and a real SQLite database; the normal inspector
  crawls them through a test-only loopback `AddressPolicy`. They exist to exercise transactional behaviour that a
  public site cannot legitimately be asked to accept writes for. They are **not** evidence of universal support.

---

## 2. Runs and decisions

### 2.1 Live public sites

| # | Input URL | Type | Pages | Observed capabilities | Architecture decision | Outcome | Output |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | `https://www.djangoproject.com/` | live public crawl | 8 | documentation/content browsing, no write affordance | `frontend_only`, `decided`, `R7_READ_ONLY_PRODUCT` | static reconstruction built | `output/b24/B24 Django Foundation Desk` |
| B | `https://simonwillison.net/` | live public crawl | 8 | article/blog reading, no write affordance | `frontend_only`, `decided`, `R7_READ_ONLY_PRODUCT` | static reconstruction built | `output/b24/B24 Field Notes Journal` |
| C | `https://books.toscrape.com/` | live public crawl | 8 | catalogue browsing; checkout/cart not exercised | `needs_user_input`, `R1_COMMERCE_TRANSACTION` | **blocked** `blocked.needs_user_input` naming `cap.order_creation`, `cap.persistent_cart`; catalogue-only frontend built | `output/b24/B24 Reading Room Catalogue` |

A and B were also offered to the full-stack route, which refused them by design
(`refused.route_architecture_mismatch`: frontend-only runs are owned by the static route). That refusal is the
correct contract behaviour, not a failure.

C is the important negative test: the system did **not** invent checkout, order or payment behaviour it had not
observed. The catalogue-only build contains no `/orders`, checkout or payment surface.

### 2.2 Controlled fixtures

Each fixture was crawled by the normal inspector, produced a `full_stack` / `decided` / `R2_OBSERVED_WRITES`
decision, drafted a contract that validated, was sealed, and required explicit owner approval before generation.

| # | Scenario | Pages | Observed operations | Draft outcome | Approval | Generated |
| --- | --- | --- | --- | --- | --- | --- |
| D | commerce (`order`) | 3 | read, create, update, transition | `blocked.missing_approved_schema` | approved (4 operations), sealed | yes |
| E | booking (`booking`) | 3 | read, create, update, transition | `blocked.missing_approved_schema` | approved (4 operations), sealed | yes |
| F | admin (`member`) | 4 | read, create, update | `blocked.missing_approved_schema` | approved (3 operations), sealed | yes |
| G | social (`post`) | 3 | read, create, update | `blocked.missing_approved_schema` | approved (3 operations), sealed | yes |

Generated outputs:

- `output/b24/B24 Lantern Goods Order` (commerce)
- `output/b24/B24 Harbour Rooms Booking` (booking)
- `output/b24/B24 Northwind Operations Member` (admin)
- `output/b24/B24 Common Room Post` (social)

Each is a self-contained project: `backend/` (Django, resource app + `accounts`), `frontend/` (React + TypeScript +
Vite), `openapi/openapi.json`, `README.md`, 2,528 files including installed `node_modules`. Earlier `(pre-repair*)`
copies were retained untouched and were not overwritten.

The generated API mounts the resource at its **singular** path derived from the contract
(`/api/order/`, `/api/booking/`, `/api/member/`, `/api/post/`). The earlier verifier's plural paths were corrected;
every HTTP result below was produced against the singular routes.

---

## 3. Backend and HTTP verification

Method: each project was copied to a fresh temp root, migrated into a temp SQLite database, seeded with three users
(`owner`, `carol` staff, `other`), served by `manage.py runserver` on a private port, and driven by
`b24_verify_app.py` with a real cookie/CSRF session. Every status code recorded was read from the actual response;
results are stored in `b24_audit/verify_{commerce,booking,admin,social}.json`.

### 3.1 Probe results

| Probe | commerce | booking | admin | social |
| --- | --- | --- | --- | --- |
| Anonymous list | 403 | 403 | 403 | **200** (public feed, by design) |
| Anonymous create | 403 | 403 | 403 | 403 |
| Owner login | 200 | 200 | 200 | 200 |
| Wrong password | 403 | 403 | 403 | 403 |
| Create with server-owned fields in body (mass assignment) | 201, stored owner/tenant/status from server (1/101/pending) | 201, (1/101/requested) | 201, owner null, tenant 101 | 201, owner 1, tenant null |
| POST without CSRF token | 403 | 403 | 403 | 403 |
| Missing required field | 400 | 400 | 400 | 400 |
| Negative quantity | **201 (accepted)** | n/a | n/a | n/a |
| Detail read (owner) | 200 | 200 | 200 | 200 |
| Cross-tenant read | 404 | 404 | 404 | 200 (public resource) |
| Cross-tenant update | 404 | 404 | 404 | 404 |
| Owner update | 200 | 200 | 200 | 200 |
| SQL-injection payload | 200, stored literally | 200, stored literally | 200, stored literally | 200, stored literally |
| DELETE | 405 | 405 | 405 | 405 |
| Workflow transition | 200 | 200 | n/a (no transition) | n/a |
| Invalid transition | 409 | 409 | n/a | n/a |
| Non-staff transition | 403 | 403 | n/a | n/a |
| Non-staff list / create | n/a | n/a | 403 / 403 | n/a |
| Public feed / anonymous create | n/a | n/a | n/a | 200 / 403 |
| Duplicate submission | 201 then **409** | 201 then **409** | 201 then **409** | 201 then **400** |

Persistence was confirmed by re-reading rows through HTTP and by direct SQLite row counts after the probes
(`order`/`booking`/`member`/`post` tables present, rows committed). Tenant scoping is exercised where the contract
declares a tenant; social is untagged by design (`tenant_scoped: false`), which is why its cross-tenant read is 200.

Generated Django suites, run inside each app: commerce 10, booking 10, admin 6, social 4 — all `OK`.
`manage.py check`, `makemigrations --check` and `migrate` are green for all four; recorded in the same JSON files.

### 3.2 Defects found and repaired during B2.4

| # | Defect | Repair | Regression test |
| --- | --- | --- | --- |
| 1 | POST forms to `/api/` were not recognised as write affordances | `site_spec/hypotheses.py` | `WriteAffordanceTests` |
| 2 | Admin module failed `admin.E108` when the contract had no tenant | conditional `tenant_id` in `fullstack/generation/backend.py` | `test_b234_generation` |
| 3 | Generated tests seeded `tenant_id` unconditionally | seed only when `_needs_tenant()` | regression test added |
| 4 | Duplicate/integrity failure returned 500 / hung | `ERRORS_MODULE` maps `IntegrityError` → 409 envelope; verified 201 → 409 | `test_b234_generation` |
| 5 | Generated test client signed in as staff even for owner-scoped access | sign in as staff only when read mode is `staff` | regression test added |
| 6 | Harness deleted temp dirs while a killed Windows `runserver` still held SQLite; combined suites errored in `tearDownClass` | wait after `kill()`, close the SQLite connection explicitly, `ignore_cleanup_errors=True` for the Windows temp dirs | combined run (30 tests) now green |

Defect 6 was reproduced twice in a combined process and did not occur when suites ran alone; the fix addresses the
cause (unreaped child + unclosed connection), and the combined suite now exits 0.

---

## 4. Frontend verification

### 4.1 Production builds

Command in each `frontend/`: `npm run build` → `tsc --noEmit && vite build`, using the existing lockfile and
`node_modules`; no dependency changes.

| App | Result | JS | CSS |
| --- | --- | --- | --- |
| Lantern Goods Order | exit 0, built in 680 ms | 148.46 kB (gzip 47.96 kB) | 0.78 kB |
| Harbour Rooms Booking | exit 0, built in 690 ms | 148.44 kB (gzip 47.94 kB) | 0.78 kB |
| Northwind Operations Member | exit 0, built in 725 ms | 148.01 kB (gzip 47.82 kB) | 0.78 kB |
| Common Room Post | exit 0, built in 712 ms | 147.98 kB (gzip 47.82 kB) | 0.78 kB |

TypeScript checking is part of that command, so a passing exit means both the typecheck and the bundle succeeded.

### 4.2 Browser and responsive checks

Tooling: Playwright driving the installed Chrome (`channel="chrome"`; the bundled browser was unavailable). Each app
was served with its real backend and Vite dev server; the browser logged in as the seeded staff user `carol`,
created a record through the UI, and reloaded to confirm the row. Results in
`b24_audit/browser_{commerce,booking,admin,social}.json`.

| App | Login rendered | Create via UI | Row visible | Desktop overflow | Mobile overflow | Screenshots |
| --- | --- | --- | --- | --- | --- | --- |
| commerce | yes | yes | yes | none | none | `commerce-desktop.png`, `commerce-mobile.png` |
| booking | yes | yes | yes | none | none | `booking-desktop.png`, `booking-mobile.png` |
| admin | yes | yes | yes | none | none | `admin-desktop.png`, `admin-mobile.png` |
| social | yes | yes | yes | none | none | `social-desktop.png`, `social-mobile.png` |

No page errors were recorded in any run. Each run logged exactly one console error, an unlabelled 404. A direct
network probe of the built bundle confirmed the request is `GET /favicon.ico` (the generated `index.html` declares
no icon); it is benign and is not an API failure. The older `*-login-failed.png` / `*-create-failed.png` files are
stale artifacts of an earlier harness mistake (`DEBUG=0` blocked the Vite origin) and are superseded by the
`-desktop.png` / `-mobile.png` pairs.

Note on configuration: browser runs used `DJANGO_DEBUG=1` because the generated settings only allow the Vite dev
origin in DEBUG (documented in `config/settings.py`); all HTTP security probes were run with `DJANGO_DEBUG=0`.

**Not verified:** static apps A, B and C were not opened in a browser in this phase, so their visual fidelity and
responsive behaviour are unclaimed. Their builds and generated files were inspected only.

---

## 5. Regression suites

Run serially with `venv/Scripts/python.exe -m unittest <modules>`; logs kept outside the repository.

| Group | Modules | Result |
| --- | --- | --- |
| B2.4 acceptance / functional | `test_b235_acceptance`, `test_b234_acceptance`, `test_b236_functional` | **30 tests, OK, 3 skipped** (frontend build gated by `B235_FRONTEND=1`; network-dependent cases skipped) |
| Core B2.3.x + spec/plan/semantics | `test_site_spec`, `test_website_plan`, `test_site_semantics`, `test_b231_entities`, `test_b232_contract`, `test_b233_access`, `test_b233_approval_binding`, `test_b233_migration`, `test_b233_operations`, `test_b234_generation`, `test_b235_intake` | **515 tests, OK, 1 skipped** |

`test_b236_live.py` was not run: it requires live network access and is not part of the acceptance gate here.

Generated application suites: 10 + 10 + 6 + 4 = 30 tests, all `OK` (see §3.1).

---

## 6. Scoring

Rubric: inspection 15, understanding 20, architecture/contract 15, frontend 15, backend 20, security 10,
build/runtime 5. Points are awarded only for behaviour actually observed. For frontend-only products the backend
category is **N/A** and the score is normalised over 80.

### 6.1 Live public sites

| Category | A Django Foundation Desk | B Field Notes Journal | C Reading Room Catalogue |
| --- | --- | --- | --- |
| Inspection (15) | 15 — 8 pages, all 200 | 15 — 8 pages, all 200 | 15 — 8 pages, all 200 |
| Understanding (20) | 15 — read-only product recognised; content fidelity not visually reviewed | 15 — read-only product recognised; content fidelity not visually reviewed | 18 — commerce capabilities correctly named as unresolved |
| Architecture / contract (15) | 15 — `R7` correct; full-stack route refused | 15 — `R7` correct; full-stack route refused | 15 — `R1` blocked instead of inventing checkout |
| Frontend (15) | 11 — builds, generated pages; no browser/responsive check | 11 — same | 11 — catalogue-only build; no browser check |
| Backend (20) | N/A | N/A | N/A |
| Security (10) | 7 — no server surface; headers/CSP not inspected | 7 — same | 7 — same |
| Build / runtime (5) | 5 | 5 | 5 |
| **Total** | **68 / 80 (85%)** | **68 / 80 (85%)** | **71 / 80 (89%)** |
| **Status** | PASS WITH LIMITATIONS | PASS WITH LIMITATIONS | PASS WITH LIMITATIONS |

### 6.2 Controlled full-stack fixtures

| Category | D commerce | E booking | F admin | G social |
| --- | --- | --- | --- | --- |
| Inspection (15) | 15 | 15 | 15 | 15 |
| Understanding (20) | 19 | 19 | 19 | 19 |
| Architecture / contract (15) | 13 | 13 | 13 | 13 |
| Frontend (15) | 13 | 13 | 13 | 13 |
| Backend (20) | 15 | 14 | 15 | 15 |
| Security (10) | 9 | 9 | 9 | 9 |
| Build / runtime (5) | 5 | 5 | 5 | 5 |
| **Total** | **89 / 100** | **88 / 100** | **89 / 100** | **89 / 100** |
| **Status** | PASS WITH LIMITATIONS | PASS WITH LIMITATIONS | PASS WITH LIMITATIONS | PASS WITH LIMITATIONS |

Deductions are tied to observed gaps, not to missing features that were never promised:

- **Architecture/contract −2:** the contract vocabulary cannot express uniqueness/conflict constraints, so booking
  conflict prevention is not representable; `delete` has no `delete_record` effect and generated APIs return 405.
- **Backend:** negative quantity accepted (commerce, −2); duplicate submission returns 409 rather than being
  idempotent (−1); booking has no conflict guard (−1, on top of the contract gap).
- **Frontend −2:** builds, real UI create, persistence and both viewports verified, but no visual-diff review and one
  benign favicon 404 per page load.
- **Security −1:** every probe behaved correctly (CSRF, mass assignment, tenant isolation, SQLi stored literally,
  method refusal); no idempotency key and no rate limiting are implemented.

No points were awarded for anything not observed: no static-site browser test, no live-site backend, no deployment.

---

## 7. Known limitations and blockers

1. **Booking conflicts** cannot be expressed: the contract has no constraints vocabulary
   (`generation.constraints_unsupported`). Duplicate bookings are therefore accepted.
2. **Idempotency** is absent; a repeated create yields a second row or a 409, never a deduplicated response.
3. **Deletion** is not honest: `delete` has no `delete_record` effect, so DELETE returns 405.
4. **Inventory consistency** is not modelled.
5. **Commerce quantity validation** accepts negative values (201).
6. **Static outputs A/B/C** were not browser-verified; only build and file inspection.
7. Fixtures demonstrate transactional support for the four modelled scenarios only; they do not establish that
   arbitrary websites are supported.

---

## 8. Artifacts

- Audit results: `b24_audit/verify_{commerce,booking,admin,social}.json`,
  `b24_audit/browser_{commerce,booking,admin,social}.json`
- Per-run audits: `b24_audit/{corporate_django,blog_simon,store_books,fixture_commerce,fixture_booking,fixture_admin,fixture_social}/`
  (inspection, decision, contract, approvals, sealed hashes, live stages, semantics)
- Screenshots: `b24_audit/screenshots/{commerce,booking,admin,social}-{desktop,mobile}.png`
- Harnesses: `b24_live.py`, `b24_fixture_site.py`, `b24_verify_app.py`, `b24_browser_check.py`, `b24_scenarios.py`
- Deliverables: the seven directories listed in §2; `(pre-repair*)` copies retained.

## 9. Final state

- HEAD unchanged at `566a6597876c956bff02a603a3a7ae2352dbb547` on `main`.
- No files staged, committed, pushed, or deployed.
- The only source edits in this phase are the six listed repairs and the test-harness cleanup fix; every one is
  accompanied by a passing regression.
