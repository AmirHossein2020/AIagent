# Phase B1 — Independent Code Audit (Read-Only)

**Scope:** `site_semantics/` (12 modules), `site_semantics_tests/` (2 files), `test_site_semantics.py`.
**Method:** static reading of every module, execution of the real recorded fixtures (`dukadoll`, `books.toscrape`, `blog.python.org`, `docs.python.org`, `python.org`), in-memory adversarial probes (plans deep-copied in memory; no repository file edited), and both test suites under `venv/Scripts/python.exe`.
**Constraints honoured:** no file modified except this report, no package installed, no network, no Git mutation, no generation/workflow run.

## Verdict summary

| # | Section | Verdict |
|---|---|---|
| 1 | Persian commerce semantics | **FAIL** |
| 2 | Architecture gating | **PARTIAL** |
| 3 | Assumption security | **FAIL** |
| 4 | Evidence integrity | **PARTIAL** |
| 5 | Entity and resource safety | **PARTIAL** |
| 6 | Validation and determinism | **PARTIAL** |
| 7 | Tests | **PASS** (coverage gaps listed) |

**Final verdict: NOT READY FOR B2** — two defects (D1 generation gate, D2 approved-scope resource leak) are directly consumed by B2 and must be fixed first; D3 (Persian add-to-cart false positive) silently corrupts the intent that B2 would branch on.

---

## 1. Persian commerce semantics — FAIL

### 1.1 The Dukadoll fixture itself is analysed correctly

Real evidence recorded in `f23_audit/dukadoll.com/website_plan.json`:

| Element | Signal | Evidence | Result |
|---|---|---|---|
| `button` "بریم برای خرید 💕" at `html > body > main > div > section > div:nth-of-type(2) > button` | `S_COMMERCE_CTA` (group `commerce_intent`), match `بریم برای خرید` | `ev-0013`, kind `selector` | `cap.commerce_entry` = **OBSERVED, 1.0** |
| card div "عروسک ماهرخ زیتونی … ۴٬۴۱۰٬۰۰۰ تومان انتخاب " | `S_PRICE` (group `pricing`), match `۴٬۴۱۰٬۰۰۰ تومان` | `ev-0016`, kind `selector` | same finding, second group |
| — | `S_ADD_TO_CART` (`site_semantics/signals.py:57-63`) | no match anywhere | `cap.add_to_cart` **absent**; recorded in `unknown_ledger` with `conclusive: false` |
| — | commerce intent + 3 product routes | — | `cap.persistent_cart`, `cap.order_creation` = `ESSENTIAL_PRODUCT_REQUIREMENT` / `unapproved`; `cap.payment_processing`, `cap.shipping_integration` = `UNKNOWN_UNSUPPORTED` |

So the headline claim holds **for this fixture**: "بریم برای خرید" is *not* classified as `add_to_cart`. Detector = `capabilities.detect` (`site_semantics/capabilities.py:292`) → `classify.text_hits` (`classify.py:221`) → `classify.evaluate` (`classify.py:307`); the five layers stay distinct: navigation entry (`cap.commerce_entry`), product routes (`cap.catalog_routes`), add-to-cart (`cap.add_to_cart`, absent), persistent cart (requirement), order creation (requirement).

### 1.2 Defect D3 — a cart *destination* is reported as add-to-cart

`S_ADD_TO_CART` (`signals.py:57-63`) is

```
add to (?:basket|cart|bag)|in den warenkorb|ajouter au panier|افزودن به سبد|سبد خرید
```

and declares the `navigation` channel. `سبد خرید` is the Persian noun **"shopping cart"**, not the verb "add to cart". Probe (Dukadoll plan + one primary-nav item):

| nav label | `cap.add_to_cart` | `cap.commerce_entry` |
|---|---|---|
| `سبد خرید` | **OBSERVED (1.0)** | OBSERVED |
| `Cart` | absent | OBSERVED |
| `Shopping cart` | absent | OBSERVED |
| `افزودن به سبد` | OBSERVED | OBSERVED |
| `خرید` | absent | OBSERVED |
| `بریم برای خرید` | absent | OBSERVED |

A plain "Cart" link is enough to claim, at confidence 1.0, that the site can add items to a basket (`intent.cart_affordance` also flips to `true`, `capabilities.py:225-236`). The English patterns do not have this bug, so the detector is asymmetric between languages — the exact failure mode this phase was asked to prevent.

### 1.3 Defect D4 — one element satisfies two capabilities (conflation)

`S_COMMERCE_CTA` (`signals.py:64-70`) contains the bare alternative `خرید`, so the real Persian add-to-cart label `افزودن به سبد خرید` matches **both** `S_ADD_TO_CART` and `S_COMMERCE_CTA`. Probe with that control added: `cap.add_to_cart` OBSERVED **and** `cap.commerce_entry` OBSERVED, from the same button. Operationally harmless for gating (both are affordances) but it double-counts one observation and makes `cap.commerce_entry` claim a "purchase journey entry" wherever any label contains the word "buy". `S_COMMERCE_CTA` also matches `خرید` on editorial sites ("خرید بلیت"), which would set `intent.commerce` and block generation with `needs_user_input`.

---

## 2. Architecture gating — PARTIAL

### 2.1 Blocked cannot become a backend — enforced in two independent places

`site_semantics/architecture.py:35` `decide()`, blocked branch at `:139-146` and the state matrix at `:155-160`:

```python
if blocking:
    architecture = "frontend_only"
    state = "needs_user_input"
    required = []
    resources = []
```

`wants_backend` (`:70`) is only set by an observed write entity or an approved requirement, and the `full_stack` branch is reachable only when `blocking` is empty **and** `wants_backend` is true (`:161-166`). `validate_decision` re-checks the same invariant independently (`validator.py:442-457`: `decision.blocked_architecture`, `decision.blocked_requires`, `decision.blocked_reason`), so a tampered artifact is rejected even if `decide()` were bypassed. Confirmed: Dukadoll → `frontend_only` / `needs_user_input` / `R1_COMMERCE_TRANSACTION`, `required_capabilities: []`, `backend_scope.resources: []`.

### 2.2 Defect D1 — a blocked decision still carries a generation route

`architecture.py:193`:

```python
"generation_route": "full_stack_website" if architecture == "full_stack" else "static_reconstruction",
```

Actual Dukadoll output:

```json
{"architecture": "frontend_only", "decision_state": "needs_user_input",
 "rule_id": "R1_COMMERCE_TRANSACTION", "generation_route": "static_reconstruction",
 "demo": false, "required_capabilities": []}
```

and `validate_decision(...)` returns `ok: True` for exactly that object (`validator.py:467` only checks the architecture→route mapping). The `provisional`/demo decision produces the *same* `generation_route` string. Therefore:

- `needs_user_input` **can** enter a generation route — the static one. Nothing in this package makes the route fail-closed; the only discriminator is `decision_state`, a free string that a consumer must remember to check.
- `frontend_only` does not *authorize* a backend (that part is sound), but `frontend_only` + `needs_user_input` is indistinguishable, at the `generation_route` level, from `frontend_only` + `decided`.
- There is no gate function (`can_generate(decision)` or an exception) in `site_semantics/__init__.py`; B2 would have to re-implement the check.

**Enforcing code:** `architecture.py:155-160` (state), `validator.py:442-457` (invariant). **Missing:** fail-closed route emission or an explicit gate.

---

## 3. Assumption security — FAIL

### 3.1 What is genuinely enforced

`assumptions._validate_entry` (`assumptions.py:111-153`) requires all seven fields (`:114`), a ≥12-character statement, non-empty scope and provenance, a parseable ISO timestamp (`:129`), `explicit_approval is True` (`:130`), a non-empty capability allow-list, and only catalogued capabilities. `load` (`:155`) rejects malformed and duplicate entries into `ledger.rejected` instead of approving them. Verified by the suite (`AssumptionTests`): no explicit approval → no backend; empty timestamp → rejected; unknown capability → rejected.

### 3.2 Happy-path scoping is correct

With `ASM-CART-01` permitting only `cap.persistent_cart` + `cap.order_creation`: `required_capabilities = [cap.order_creation, cap.persistent_cart]`, `resources = [order, order_line]`, and `cap.payment_processing` / `cap.shipping_integration` stay `UNKNOWN_UNSUPPORTED` with status `unsupported` (`capabilities.py:478-506`, `out_of_scope=True` at `:496`). Payment separately approved fires `R7_PAYMENT_APPROVED` with `resources = [payment]` only.

### 3.3 Defect D2 — approved `permitted_resources` leak into a backend scope they are excluded from

Probe: one assumption whose statement is about a **cart**, but which lists `permitted_resources: ["order","payment","account"]` and capabilities `persistent_cart, order_creation, payment_processing, shipping_integration, account_persistence`.

```
cap.payment_processing     ESSENTIAL_PRODUCT_REQUIREMENT  approved  ASM-WIDE
cap.shipping_integration   ESSENTIAL_PRODUCT_REQUIREMENT  approved  ASM-WIDE
required:  ['cap.order_creation','cap.persistent_cart']
resources: ['account','order','payment']
writes:    ['account.create','order.create','payment.create']
excluded:  ['arrange shipping (not approved; a cart approval does not authorise it)',
            'process a payment (not approved; a cart approval does not authorise it)']
validator: ok=True, no issues
```

Three contradictions in one artifact: payment/shipping are simultaneously `approved` in the analysis, `excluded` in the decision prose, and `payment.create / account.create` in the write plan. Cause: `_assumption_resources` (`architecture.py:211-218`) copies **every** `permitted_resources` of the authorising assumption, not only resources attributable to the required capabilities, and `_scope` (`:238-249`) computes `excluded` from `required_capabilities` rather than from the analysis statuses. `validate_decision` only checks resource **name shape** (`validator.py:433-440`) — there is no check that each resource is backed by a required capability.

Probe with `permitted_resources: ["order","audit_log"]` and only cart capabilities: `resources = ['audit_log','order']`, `writes = ['audit_log.create','order.create']`, `validator ok=True`. An arbitrary table can be created with no capability authorising it.

### 3.4 Defect D5 — an over-broad approval is accepted without any statement/scope cross-check

`_validate_entry` never compares `statement`/`scope` against `permitted_capabilities`, so a sentence about a cart can authorise payments, shipping and accounts at once (3.3). The allow-list is explicit, but nothing constrains it to what was approved in words; `implemented "no scope creep"` is a claim the code does not check.

### 3.5 Defect D6 — approval is not bound to the site or plan version

`_validate_entry` does not compare `scope` (free text) with `plan["source"]["url"/"origin"/"plan_id"]`. Probe: an assumption stating *"The owner approves a cart for example.org, a different site."* applied to the Dukadoll plan produced `full_stack` / `decided` / `resources: ['order']`. Any approval file can be replayed against any site, and survives unlimited re-inspection (no plan/spec hash, no revision tie).

### 3.6 Defect D7 — no expiry, future-date, or staleness check; programmatic bypass

- `_parse_time` (`assumptions.py:39`) only parses. `approved_at` of `1999-01-01`, `2999-01-01` and date-only `2026-11-01` are all **accepted**. There is no `expires_at` field (`Assumption` dataclass fields are exactly the eight at `:52-62`), so "expired" cannot be represented at all.
- `AssumptionLedger.approving` (`:92-94`) calls `permits` (`:63`) and never re-checks `explicit_approval`. Probe: constructing `Assumption(..., explicit_approval=False)` and passing `AssumptionLedger(assumptions=[...])` directly to `analyze()` yields `full_stack` / `decided` with `ASM-X` as the authorising assumption. `validate_semantics` does flag it (`assumption.invalid`), but `decide()` has already emitted the backend, and `validate_decision` then reports `ok: True`. The strictness lives in the loader, not in the consumer.

---

## 4. Evidence integrity — PARTIAL

### 4.1 Sound parts

- `EvidenceIndex.add` (`evidence.py:64-102`) rejects unknown kinds against `site_inspection.model.EVIDENCE_KINDS`, empty refs, and pages the plan does not declare; `page` is filled from the plan, not from the caller, so a citation cannot point at a fabricated URL.
- `OBSERVED` without evidence and `OBSERVED` with discounted confidence are errors (`validator.py:181-190`), and the merge logic makes any element-channel match confidence 1.0 (`classify.py:307-357`). Coverage never lowers it.
- Absence: `sufficiency` (`classify.py:360-403`) sets `negative_conclusion_allowed` only for `status == "sufficient"`; `absence()` (`:404-430`) appends the "Absence is not concluded" sentence otherwise; `validator.py:373-395` rejects a `conclusive: true` entry on a partial crawl, and `:253-259` rejects `negative_conclusion_allowed` on a non-sufficient status. Dukadoll: `partial`, 8 visited / 98 skipped, ratio 0.075, all 13 unknowns inconclusive. This is the strongest part of the layer.

### 4.2 Defect D8 — evidence plausibility is not validated, only resolvability

`_check_evidence` (`validator.py:120-160`) checks kind, non-empty ref, declared page and URL match. It does **not** check that an `OBSERVED` finding's citation is element-level, nor that the cited page belongs to the finding's own `page_ids`. Probe: `cap.commerce_entry` (observed on `page-home`) was re-pointed at `ev-0001 = {"kind": "page", "page_id": "page-blog", …}`; `validate_semantics` returned **no issues**. An observed "button" can therefore be supported by an unrelated page with no element.

### 4.3 Defect D9 — correlated signal groups satisfy the "independent groups" rule

`cap.catalog_routes` on Dukadoll: `STRONGLY_INFERRED 0.78`, groups `['catalogue_family', 'catalogue_routes']` (`group` fields at `signals.py:79-91`). Both groups are computed from the **same** `route` list: `S_PRODUCT_ROUTE` matches the prefix, `S_PRODUCT_DETAIL_FAMILY` matches the same family prefix via `entities.route_families`. They are perfectly correlated, so the two-group threshold is met by one observation repeated. `classify.evaluate` (`classify.py:307-357`) has no group-independence or anti-correlation check beyond set cardinality; `merge` (`:279-306`) merges per signal, not per group. (The `product` entity escapes only because `listing_shape` is a third, structurally different group; a site with a ≥6-row listing and one route family would still be safe, but `catalog_routes` itself is not.)

---

## 5. Entity and resource safety — PARTIAL

### 5.1 Sound parts

- An inferred entity is never writable by inference: `write_evidence.create = bool(fields)` (`entities.py:254-258`), and `fields` come only from `authoring_forms` — forms whose labels match `S_AUTHORING` (`:147-188`). Dukadoll has 0 forms → `product` STRONGLY_INFERRED with `fields: []`, `write_evidence` all false, and decision `frontend_only`.
- No field is invented from card text. Field names come only from observed controls, are `snake()`d, checked against `NAME_RE`, `RESERVED_FIELD_NAMES`, and mapped through `_INPUT_TYPES` into `SCALAR_TYPES`; anything else lands in `unmapped_fields` (`entities.py:147-188`). `field_problems` (`:337-364`) and `validator.py:299-303` re-check. Tested: `type: "json"` and `name: "id"` are rejected.
- Route-derived relationships: `_relationship` (`entities.py:298-334`) starts with `groups = ["nested_routes"]`, is `UNKNOWN_UNSUPPORTED` + `weak: True` unless the child entity was itself strongly inferred, and `validator.py:313-320` (`relationship.weak_promoted`) rejects promoting a weak one. `entities.detect` (`:243-252`) demotes any entity that only has one group.

### 5.2 Defect D2/D10 — resources that no capability authorises (see 3.3)

`audit_log` becomes a table plus `audit_log.create` from free-text `permitted_resources`; validator accepts it. Entity safety is sound; **resource** safety is not, because resources can enter the scope from an assumption without a corresponding required capability.

---

## 6. Validation and determinism — PARTIAL

### 6.1 The validators check semantics, not just shape

Verified by execution, not by reading: tampered evidence kind → `evidence.unknown_kind`; observed without evidence → `finding.observed_without_evidence`; discounted observed confidence → `confidence.observed_discounted`; single-group inference → `finding.single_signal_inference`; conclusive absence on partial crawl → `unknown.conclusive_from_partial_crawl`; cart-approved assumption granting payment → `capability.approval_not_scoped`; blocked decision with capabilities → `decision.blocked_requires`; frontend-only with resources → `scope.static_with_resources`; full-stack without resources → `scope.empty`; unapproved requirement required → `required.unapproved_requirement`; unsupported capability required → `required.unsupported_capability`. Requirement ↔ assumption linkage is re-derived from the artifact's own approved list (`validator.py:330-372`), so the check cannot be satisfied by a label alone.

### 6.2 Gaps

- **No resource→capability linkage** (`validator.py:433-440` checks `NAME_RE` only). This is what lets D2 through.
- **No evidence affinity check** (D8).
- **`decide()` does not validate its input** — it trusts `assumption_status`, so a hand-built analysis/ledger bypasses the loader (D7).
- **`unknown_ledger` entries are not checked against the capability catalogue** (`validator.py:373-395`), and `entities[].page_ids` / workflow step routes are not checked against declared pages.
- **`provisional` is not distinguished from `decided` in `generation_route`** (D1).

### 6.3 Determinism — PASS

`to_json` / `decision_to_json` (`report.py:14-20`) use fixed separators, `indent=2`, `sort_keys=False` with insertion-ordered dicts built from sorted inputs; no clock, no randomness, no set iteration in output paths (`_scope` and `_evidence` sort before returning). `merge` sorts hits by `(signal, page_ids[:1])`; `EvidenceIndex` ids are insertion-ordered over sorted signal/channel traversal. The suite's byte-identity tests (analysis JSON, decision JSON, and all four written artifacts across two runs) pass; I reproduced identity across separate processes. Markdown tables quote-escape `|` and collapse newlines (`report._cell`), so no injection through labels.

---

## 7. Tests — PASS for execution, gaps for coverage

Executed with the project virtual environment:

```
venv/Scripts/python.exe -m unittest test_site_semantics
Ran 51 tests in 0.314s
OK

venv/Scripts/python.exe -m unittest test_site_spec test_website_plan test_website_inspired test_website_request
Ran 184 tests in 177.039s
OK
```

All 235 pass. The 51 include the fixture-driven Dukadoll/booking/static/POST-search/thin/contradiction cases, evidence tampering, five validator-negative cases, and two determinism cases.

### Missing adversarial tests, with risk

| Missing test | Risk if unaddressed |
|---|---|
| Persian **cart destination** label (`سبد خرید`, nav or button) must not produce `cap.add_to_cart` | D3 ships: any Persian store with a cart link is claimed to support add-to-cart at 1.0, and `intent.cart_affordance` is wrong for B2 routing |
| Bare `خرید` in an editorial context (`خرید بلیت`, category link) must not set `intent.commerce` | A content site with a "buy tickets" link is forced into `needs_user_input` |
| One control must not satisfy both `add_to_cart` and `commerce_entry` | Double-counted observation; inflated capability table |
| `decide()` must refuse a ledger not produced by `assumptions.load` / `explicit_approval=False` | D7 bypass: backend emitted from an unapproved object; only a `validate_semantics` warning remains |
| `permitted_resources` must be authorised by a required capability (`audit_log`) | D2/D10: arbitrary tables and `.create` writes in the scope |
| Cart approval carrying payment/shipping resources must be rejected, and `explicitly_excluded` must not contradict `resources` | D2: three-way contradiction in one artifact, validator silent |
| Assumption scope must be bound to the plan/site/plan version | D6: approval replay across sites |
| `approved_at` must be bounded (future/absurd dates) | D7: stale or bogus timestamps accepted |
| A blocked decision must not expose a generation route (or must expose a distinct blocked route) | D1: B2 dispatch on `generation_route` generates a static site from a blocked decision |
| `OBSERVED` evidence must be element-level and on the finding's own page | D8: an observed finding supported by an unrelated page passes validation |
| Route-only groups must not count as two independent groups (`cap.catalog_routes`) | D9: correlated evidence passes the 2-group rule |
| A worked `test_*` for `books.toscrape.com` (48 real "Add to basket" buttons) | English add-to-cart is never exercised against a real recording, so `S_ADD_TO_CART`'s element path is only tested on synthetic plans |

---

## Defect register (no fixes applied)

| ID | Severity | Location | Defect |
|---|---|---|---|
| D1 | High | `architecture.py:193`, `validator.py:467` | `needs_user_input` still emits `generation_route: "static_reconstruction"`; no fail-closed gate distinguishing blocked from decided |
| D2 | High | `architecture.py:211-218`, `:238-249`, `validator.py:433-440` | `permitted_resources` of a cart assumption become backend tables/writes while `explicitly_excluded` claims payment/shipping are unapproved |
| D3 | High | `signals.py:57-63` (`S_ADD_TO_CART`, `سبد خرید`) | Cart destination label ⇒ `cap.add_to_cart` OBSERVED 1.0 (Persian only) |
| D4 | Medium | `signals.py:64-70` (`S_COMMERCE_CTA`, bare `خرید`) | One add-to-cart label satisfies both `add_to_cart` and `commerce_entry`; editorial "buy" links set commerce intent |
| D5 | Medium | `assumptions.py:111-153` | Statement/scope not cross-checked against `permitted_capabilities`; a cart sentence can authorise payments, shipping, accounts |
| D6 | Medium | `assumptions.py:111-153` | Approval not bound to site/plan; replays on any plan |
| D7 | Medium | `assumptions.py:39`, `:63`, `:92`; `architecture.py:35` | No expiry field, no future-date bound, `explicit_approval` not re-checked by `decide()` |
| D8 | Medium | `validator.py:120-160` | Evidence resolvability only; no element-level or page-affinity check for `OBSERVED` |
| D9 | Low/Medium | `signals.py:79-91`, `classify.py:307-357` | Route-derived groups (`catalogue_routes`, `catalogue_family`) count as independent |
| D10 | Medium | `architecture.py:236-237` | Every scope resource gets a synthetic `<resource>.create` write operation |

## Final verdict

**NOT READY FOR B2.**

The evidence/sufficiency/absence core and the determinism story are solid, and the Dukadoll fixture is analysed and decided correctly. But three defects sit exactly on the interface B2 will consume: a blocked decision still publishes a generation route (D1), an approved cart can materialise payment/account tables that the same artifact calls excluded (D2), and a Persian cart link becomes an observed add-to-cart (D3), which changes `intent` and therefore the gating decision. D1 and D2 must be fixed and covered by tests before any B2 integration; D3–D10 should be closed in the same pass because each is a small, local change.
