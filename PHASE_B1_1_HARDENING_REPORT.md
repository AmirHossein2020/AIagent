# Phase B1.1 — Security & Semantic Hardening Report

**Scope:** `site_semantics/` only, plus minimal test support in
`site_semantics_tests/` and `test_site_semantics.py`.
**Predecessor:** `PHASE_B1_INDEPENDENT_AUDIT.md` (verdict: NOT READY FOR B2).
**Boundaries honoured:** no integration with `core/orchestrator.py`, no B2 work, no
React/Django generation, no change to existing website-generation behaviour, no
Git mutations or commits, no unrelated file deletions or resets.

---

## 1. Verdict

**READY FOR B2.**

All ten audited defects (D1–D10) now fail closed, every original reproduction
has been turned into a permanent adversarial test, and both required suites
pass with no new failures (Section 6). Remaining limitations are recorded
honestly in Section 7; none of them is an open authorization bypass.

---

## 2. Defect-by-defect resolution

### D1 — A blocked decision still exposed an executable generation route

**Original reproduction (audit §2.2).** `decide()` on the Dukadoll fixture
returned `architecture="frontend_only"`, `decision_state="needs_user_input"`,
but `generation_route="static_reconstruction"`. A caller that ignored
`decision_state` and only checked "is there a static route?" would have
generated a site from a decision that explicitly said it was blocked. The
validator accepted this shape, so the artifact also validated clean.

**Fix.**
- `site_semantics/architecture.py:191-192` — `executable = False` and
  `generation_route = ""` are the initial values; they are only replaced inside
  the `decided` branch (`:221-222` static, `:227-228` full-stack).
- `site_semantics/architecture.py:235,241,256` — every decision now also carries
  `executable` and `generation_conditions`; blocked decisions list what is
  missing, provisional decisions list the demo acknowledgement required.
- `site_semantics/architecture.py:264` — new public `generation_gate(decision,
  *, acknowledge_demo=False)`: the only sanctioned way to ask "may I generate?".
  It returns an allow/deny result plus reasons; a blocked decision can never be
  allowed, and a provisional one only with `acknowledge_demo=True`
  (`:273-288`).
- `site_semantics/architecture.py:31` — `EXECUTABLE_ROUTES` names the only
  routes that may appear on an executable decision.
- `site_semantics/validator.py:456-520` — a strict gating block: `executable`
  must be a bool, an executable decision must carry a known route, a blocked
  decision must have an empty route, `executable=False`, and a non-empty
  blocking reason and conditions (`decision.blocked_route`,
  `decision.blocked_executable`, `decision.blocked_conditions`); a provisional
  decision must be non-executable with an empty route and must state its
  conditions (`decision.provisional_executable`); a decided decision must be
  executable and carry a known route (`decision.decided_not_executable`).
- `site_semantics/validator.py:577-589` — a blocked decision additionally may not
  declare a backend architecture, require capabilities, or omit its blocking
  reason.

**"No caller can read `frontend_only` as permission."** Architecture is a
description of the target, never a grant. `generation_gate` decides on
`decision_state` first, and `decide()` never emits a route for a non-`decided`
state, so there is no field combination in which `frontend_only` appears
executable while the state is blocked. The exhaustive matrix test proves this.

### D2 / D10 — `permitted_resources` leaked into backend scope; unauthorised resources accepted

**Original reproduction (audit §3.3, §5.2).** A ledger entry that approved only
`cap.persistent_cart` and listed
`permitted_resources=["cart","cart_item","order","payment","audit_log"]`
produced a full-stack scope containing `order`, `payment` and `audit_log`, with
`order.create` writes — none of which any approved capability authorised. A
cart approval therefore authorised payment processing, order creation and an
audit trail.

**Fix (capability-based, not name-based).**
- `site_semantics/signals.py:360` — `CAPABILITY_RESOURCES` is the single
  capability→resource map. `site_semantics/signals.py:442` `resources_for()` is
  the only accessor.
- `site_semantics/capabilities.py` — requirement records now set
  `permitted_resources=catalogue.resources_for(capability_id)`, so resources are
  always derived from the capability itself.
- `site_semantics/architecture.py:304` — `expected_resources(required,
  write_entities)` computes the resource set from the union of required
  capabilities plus their write entities. The scope builder
  (`architecture.py:327`) uses this and nothing else; an assumption's
  `permitted_resources` can only *narrow* the set, never widen it.
- `site_semantics/assumptions.py:223` — at load time every listed resource must
  be owned by one of the permitted capabilities, otherwise the entry is
  rejected ("resource(s) … are not owned by the permitted capabilities"). This
  is what now kills `payment`, `account` and `audit_log` under a cart approval.
- `site_semantics/validator.py:654` — `scope.resource_unauthorised` rejects any
  generated resource that no required capability owns. Additional checks reject
  resources that are required but missing, writes to unowned entities
  (`WRITE_OPERATIONS` at `validator.py:31`), approved capabilities outside the
  scope, and capabilities approved while explicitly excluded.
- **Incompatibility is explicit.** `site_semantics/signals.py:353`
  (`COMMERCE_OUT_OF_SCOPE`) names `cap.payment_processing` and
  `cap.shipping_integration` as out of scope for a cart; a cart approval cannot
  pull them in because no approved capability owns their resources, and the
  scope records them under `excluded_capabilities`.

Consequence, verified: a cart approval yields exactly
`required=[cap.order_creation, cap.persistent_cart]`,
`resources=[order, order_line]`, `write_operations=[order.create,
order_line.create]`, and no payment, shipping, account or audit resource.

### D5 / D6 — over-broad approvals and cross-site replay

**Original reproduction (audit §3.4, §3.5).** An entry whose *statement* was
"the user approved the shopping cart" but whose `permitted_capabilities`
included `cap.payment_processing` loaded without complaint: nothing compared the
sentence to the grant. Separately, an entry approved for `shop.example` was
accepted unchanged against the Dukadoll plan, because nothing bound an approval
to a site.

**Fix.**
- `site_semantics/signals.py:378` — `CAPABILITY_TOPICS`: per-capability keyword
  sets. `site_semantics/assumptions.py:210` rejects a capability whose topic
  words appear in neither the statement nor the scope ("the statement and scope
  do not mention …"). A grant can no longer exceed the sentence that approved
  it.
- `site_semantics/assumptions.py:41` — `site` is a required field;
  `normalise_site` (`:64`) reduces a URL to its host, and `source_identities`
  (`:74`) collects `origin/url/final_url/plan_id/reconstruction_id` from the
  plan. `Assumption.binds` (`:108`) compares the two.
- `site_semantics/assumptions.py:258` — `revalidate(ledger, source)` re-runs
  full entry validation and then site binding against the plan actually being
  analysed; `analyze()` calls it, so a ledger validated against one site cannot
  be reused for another. Unbound entries raise
  "{id}: the approval is bound to {site!r}, …".
- `site_semantics/validator.py:333` — `assumption.foreign_site` flags an entry
  whose site does not match the plan.

### D7 — programmatic bypass / expiry

**Original reproduction (audit §3.6).** An `Assumption` object constructed in
Python with `explicit_approval=False` still counted as an approval when placed
in a ledger, because the ledger trusted the object rather than re-reading it.
`assumption_status` was also read from a mutable analysis field, so flipping it
to "approved" enabled a backend.

**Fix.**
- `site_semantics/assumptions.py:156` — `approving` requires
  `assumption.explicit_approval is True`; `AssumptionLedger` re-reads entries
  through `_validate_entry` (`:170`), which refuses
  `explicit_approval is not True` (`:192`). A hand-built unapproved object
  authorises nothing.
- `site_semantics/architecture.py:47` — `decide()` re-loads
  `analysis["assumptions"]["approved"]` and requires
  `permits[cid] == assumption_id`, so a tampered `assumption_status` is ignored.
- **Expiry is deliberately not supported.** `assumptions.py` documents this in
  the module docstring and on `revalidate`: there is no `expires_at`, no
  implicit window, and no invented staleness policy. The validator does not
  accept an expiry field it would then have to guess about.

### D3 / D4 — Persian commerce semantics and label conflation

**Original reproduction (audit §1.2, §1.3).** The bare noun `سبد خرید`
("shopping cart") in a navigation link was reported as `cap.add_to_cart`,
because `S_ADD_TO_CART` contained the bare noun. The same single `<a>` could then
satisfy both the add-to-cart capability and the cart-destination capability —
one element, two incompatible meanings.

**Fix.**
- `site_semantics/signals.py:59-60` — `S_ADD_TO_CART` no longer contains
  `سبد خرید`; it requires an action verb (`افزودن`, `اضافه کردن`, `add to`,
  `in den warenkorb`, `ajouter au panier`, …).
- `site_semantics/signals.py:69-77` — new `S_CART_DESTINATION` for cart
  navigation/viewing, with `"exclude": r"افزودن|اضافه کردن|add to|in den
  warenkorb|ajouter au panier"` so an add-action never matches the destination
  signal.
- `site_semantics/signals.py:83` — new `S_PRODUCT_SELECT` for product
  selection, and `S_COMMERCE_CTA` (`:93`) no longer treats bare `خرید` as a
  commerce entry.
- `site_semantics/signals.py:265-268` — the capabilities are now distinct:
  `cap.add_to_cart`, `cap.cart_navigation`, `cap.product_selection`,
  `cap.commerce_entry`; each maps to exactly one action signal (plus
  `S_PRICE` for entry).
- `site_semantics/classify.py:221` — `text_hits` honours a signal's `exclude`
  regex, so exclusion is enforced where hits are produced.
- **Semantic layers kept distinct:** commerce entry (`S_COMMERCE_CTA`),
  product selection (`S_PRODUCT_SELECT`), cart destination
  (`S_CART_DESTINATION`), add-to-cart action (`S_ADD_TO_CART`), persistent cart
  (`cap.persistent_cart`, requirement-only) and order creation
  (`cap.order_creation`, requirement-only). Requirement-only capabilities have
  no label signal, so no page label can satisfy them.

**Dukadoll preserved:** the fixture still decides
`frontend_only / needs_user_input` with `cart_affordance=False`; its CTA remains
a commerce entry and its cart link is only `cap.cart_navigation`.

### D8 — evidence plausibility was not page-checked

**Original reproduction (audit §4.2).** A finding on one page could cite an
evidence entry whose `page_id` belonged to a completely different page, and the
validator accepted it because it only checked that the referenced id resolved.

**Fix.** `site_semantics/validator.py:125` — `_check_evidence(..., page_ids=…)`
compares each entry's `page_id` against the pages the finding itself was
observed on, emitting `evidence.foreign_page` (`:170`). `ELEMENT_EVIDENCE`
(`:30`) restricts element-level kinds to `selector`/`form`/`link`.

### D9 — correlated signals satisfied the independence rule

**Original reproduction (audit §4.3).** Several signals derived from the same
route family (e.g. `catalogue_routes` and `catalogue_family`) counted as two
independent groups, so a classification that required two independent sources
passed on one source described twice.

**Fix.** `site_semantics/signals.py:413` — `GROUP_FAMILIES` collapses correlated
families onto one canonical group (`catalogue_routes`/`catalogue_family` →
`routes`), with `group_family()` (`:437`). `site_semantics/classify.py:313` —
`independent_groups()` applies the collapse and is used by `evaluate`
(`:329`); `site_semantics/entities.py:191` uses the same function for entity
demotion; `site_semantics/validator.py:179` (`_check_classification`)
re-infers independence, so a hand-written analysis cannot claim two groups where
only one exists.

---

## 3. Test support changes

- `site_semantics_tests/fixtures.py` — added a `SITE` map (site identities for
  the fixtures), a `site` parameter on `assumption()`, and a booking site
  identity, so approvals are always bound to a real site.
- `site_semantics/__init__.py` — exports `generation_gate`,
  `expected_resources`, `EXECUTABLE_ROUTES`.
- `site_semantics/report.py` — markdown/JSON decision output includes
  `executable` and `generation_conditions`.
- `site_semantics/analyze.py` — calls `assumptions.revalidate(ledger, source)`;
  `SEMANTICS_VERSION` unchanged at `1.0`, decision version bumped to `1.1`
  (`architecture.py:25`) with the validator accepting both `1.0` and `1.1`
  (`validator.py:27`).

---

## 4. New adversarial tests

`test_site_semantics.py`: 86 tests total, **35 new**, in five new classes.

**`GenerationGatingTests` (line 600)** — every architecture × decision_state ×
route combination.
- `test_blocked_decision_exposes_no_route_and_no_execution` (:613)
- `test_gate_refuses_a_blocked_decision_with_a_forged_static_route` (:623)
- `test_gate_refuses_a_blocked_decision_promoted_to_full_stack` (:630)
- `test_frontend_only_is_not_permission_when_the_decision_is_blocked` (:642)
- `test_demo_is_not_executable_until_acknowledged` (:652)
- `test_unknown_state_is_refused` (:663)
- `test_every_architecture_state_route_combination` (:666)

**`PersianCommerceSemanticsTests` (line 696)** — the nine required labels.
- `test_cart_destination_navigation_is_not_add_to_cart` (:713) — `سبد خرید`,
  `مشاهده سبد خرید`, `View cart`, `Shopping cart`
- `test_add_to_cart_actions_are_observed_and_are_not_destinations` (:722) —
  `افزودن به سبد خرید`, `اضافه کردن به سبد`, `Add to cart`
- `test_product_selection_is_its_own_capability` (:730) — `انتخاب محصول`
- `test_no_cart_label_satisfies_two_cart_capabilities` (:736)
- `test_dukadoll_cta_stays_a_commerce_entry` (:759)
- `test_bare_buy_word_is_not_a_commerce_entry` (:766) — `بریم برای خرید`

**`AssumptionSecurityTests` (line 776)** — D2/D5/D6/D7.
- `test_a_cart_statement_cannot_grant_payment` (:787)
- `test_a_cart_statement_cannot_grant_accounts_or_shipping` (:798)
- `test_a_resource_no_capability_owns_is_refused` (:806)
- `test_a_payment_resource_is_refused_under_a_cart_approval` (:813)
- `test_resources_come_from_capabilities_even_when_none_are_listed` (:820)
- `test_an_approval_from_another_site_is_refused` (:827) — replay
- `test_an_approval_without_a_site_is_refused` (:835) — malformed
- `test_a_vague_scope_cannot_grant_a_backend` (:840) — insufficiently scoped
- `test_a_hand_built_unapproved_assumption_authorises_nothing` (:859)
- `test_a_tampered_approval_status_does_not_authorise_generation` (:878)
- `test_cart_approval_excludes_payment_and_shipping_explicitly` (:887)
- `test_an_independent_payment_approval_joins_the_scope` (:898) — the positive
  control: a genuinely separate approval does authorise payment
- `test_validator_flags_a_foreign_site_entry` (:911)
- `test_validator_flags_an_unauthorised_resource` (:917)
- `test_validator_flags_a_write_to_an_unbounded_resource` (:924)
- `test_validator_flags_an_approved_capability_outside_the_scope` (:931)
- `test_validator_flags_an_excluded_yet_approved_capability` (:941)
- `test_expiry_is_documented_as_unsupported` (:950)

**`EvidenceAffinityTests` (line 958)**
- `test_observed_evidence_on_a_foreign_page_is_rejected` (:969)

**`CorrelatedSignalTests` (line 987)**
- `test_route_only_capability_is_not_strongly_inferred` (:998)
- `test_the_product_entity_survives_on_an_independent_listing` (:1006)
- `test_a_route_family_alone_is_a_weak_candidate` (:1012)

Existing tests were preserved; the only edits to them are the blocked-route
assertions that encoded the old (defective) shape, updated to the fail-closed
one.

---

## 5. Defect register → resolution map

| Defect | Description | Resolution |
| --- | --- | --- |
| D1 | blocked decision exposed a route | empty route + `executable: false` + `generation_gate` + validator gating |
| D2 | `permitted_resources` widened scope | capability-derived resources; subset-only narrowing |
| D3 | `سبد خرید` read as add-to-cart | bare noun removed; `S_CART_DESTINATION` added |
| D4 | one label satisfied two capabilities | `exclude` regex; one action signal per capability |
| D5 | over-broad approval accepted | `CAPABILITY_TOPICS` statement/scope cross-check |
| D6 | approval not site-bound | required `site`, `normalise_site`, `revalidate` |
| D7 | programmatic bypass; no expiry | ledger re-validation; expiry documented unsupported |
| D8 | evidence not page-affine | `_check_evidence(page_ids=…)` → `evidence.foreign_page` |
| D9 | correlated groups counted as independent | `GROUP_FAMILIES` + `independent_groups()` everywhere |
| D10 | unauthorised resources in scope | `scope.resource_unauthorised` + ownership checks |

---

## 6. Test results

Executed in the project `venv`, `PYTHONIOENCODING=utf-8`:

```
venv/Scripts/python.exe -m unittest test_site_semantics
----------------------------------------------------------------------
Ran 86 tests in 0.353s
OK (skipped=1)
```

The single skip is pre-existing and unrelated to this phase:
`ValidatorTests.test_single_group_inference_is_rejected … skipped 'no strongly
inferred capability in this fixture'` — the fixture legitimately has no strongly
inferred capability to demote. Its correlated-group logic is covered instead by
`CorrelatedSignalTests` and `test_every_architecture_state_route_combination`.

```
venv/Scripts/python.exe -m unittest test_site_spec test_website_plan \
    test_website_inspired test_website_request
----------------------------------------------------------------------
Ran 184 tests in 85.882s
OK
```

No failures, no errors, no new skips. (The trailing "Generation failed at stage
'planner' … provider down" line in the regression output is a deliberately
simulated failure asserted by an existing test, not a regression.)

---

## 7. Remaining limitations

1. **No approval expiry.** By design: there is no `expires_at` field, no
   implicit window and no staleness heuristic. A ledger approving a site remains
   valid for that site until a human removes it. This is documented in
   `site_semantics/assumptions.py`; adding expiry later requires a real policy
   decision, not a default.
2. **Site binding is host-level.** `normalise_site` compares hosts (and
   `plan_id`/`reconstruction_id` when present). Two different plans on the same
   host are not distinguished unless those ids are present in both the plan and
   the approval.
3. **Topic cross-check is keyword-based.** `CAPABILITY_TOPICS` catches a grant
   that the statement never mentions, but a statement written to contain every
   topic word would pass. It raises the cost of an over-broad approval; it is
   not a semantic parser. The resource-ownership check remains the hard
   boundary.
4. **`S_CART_DESTINATION`/`S_ADD_TO_CART` are lexical.** Persian and English
   phrases listed in the requirements are covered, plus German/French action
   verbs; unusual phrasings or transliterations can still be missed, which
   fails toward *not* claiming an affordance.
5. **Semantics version still `1.0`.** The decision version moved to `1.1`; the
   analysis version did not, because the analysis schema is unchanged (only its
   guarantees are stricter).
6. **No end-to-end check.** B1.1 is a library-layer change; it was not exercised
   through `core/orchestrator.py` by design, and no site was generated.

---

## 8. Protected files and behaviour

Verified byte-identical to the pre-phase verified snapshot
(`D:/AIagent_backups/AIagent_source_20261121_140342_verified`) using `cmp`:

- `core/orchestrator.py` — IDENTICAL
- `core/website_request.py` — IDENTICAL
- `core/domain.py` — IDENTICAL
- `site_spec/builder.py` — IDENTICAL
- `website_plan/adapter.py` — IDENTICAL
- `website_plan/validator.py` — IDENTICAL
- `agents/domain_generator.py` — IDENTICAL
- `test_website_request.py` — IDENTICAL
- `website_inspired/{__init__,__main__,brief,content,design,frontend,generate,verify}.py` — all IDENTICAL

(`git status` shows modifications in some of these paths relative to `HEAD`;
those predate this phase and are byte-identical to the verified snapshot. The
11,673 pre-existing deletions in `git status` are untouched. No Git mutation or
commit was performed.)

Existing URL-generation behaviour is unchanged: a decided `frontend_only`
decision still reports `generation_route="static_reconstruction"`, which the
blog, docs and marketing tests depend on. Only blocked and provisional decisions
changed, from an executable route to none — the defect this phase existed to
close.

---

## 9. Verdict

**READY FOR B2.**

All audited defects D1–D10 fail closed under adversarial tests, the two required
suites pass (86 with one pre-existing skip; 184 clean), the protected surface is
byte-identical, and the remaining limitations are documented and none of them
re-opens an authorization path.
