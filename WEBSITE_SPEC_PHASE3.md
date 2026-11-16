# Phase 3 — WebsiteSpec Builder and Validator

**Status: READY.** Real Phase 2 inspection results (python.org and mozilla.org, both archived and
freshly crawled) are transformed into schema-conformant, evidence-backed `WebsiteSpec` JSON that passes
an independent validator with **0 errors** and byte-identical output on rebuild.

Nothing in this phase touches the Planner, the Orchestrator, the generation pipeline, or the Phase 2
inspection artifacts. `site_spec` imports `site_inspection` and the standard library only.

---

## 1. Architecture and module responsibilities

```
site_spec/
  __init__.py     public surface: build_spec, validate_spec, to_json, to_markdown, write_artifacts
  normalize.py    pure helpers: page ids, route keys, colour keys, slugs, Jaccard, labels
  analysis.py     cross-page rules (nav grouping, shared sections, duplicates, conflicts, hierarchy, tokens)
  builder.py      inspection dict -> WebsiteSpec dict (deterministic, evidence-copying)
  validator.py    spec dict -> ValidationReport (independent of the builder; 70 stable codes)
  report.py       spec -> JSON / Markdown / validation.json persistence
  __main__.py     CLI: build+validate from an inspection.json, or inspect a URL first, then build
```

| Module | Owns | Deliberately does not |
|---|---|---|
| `normalize` | one canonical spelling per route, colour, slug, label set | know about pages or inspection input |
| `analysis` | cross-page facts: which regions repeat, which tokens are global, which pages are duplicates, which observations conflict | decide what a page is *for* |
| `builder` | the specification: identity, pages, IA, design, assets, interactions, gaps, provenance | validate itself |
| `validator` | judgement of a spec dict it did not produce | import builder internals or mutate the spec |
| `report` | human and machine artifacts | add information that is not in the spec |

The validator never imports the builder. A spec read from disk, hand-edited, or truncated is judged on
its own contents, which is the only way "the JSON passes validation" means anything.

## 2. WebsiteSpec schema implementation

The Phase 1 `WebsiteSpec v1.0` schema is implemented as documented (`F21_WEBSITE_RECONSTRUCTION_PHASE1.md`
§5.3), not redesigned:

`spec_version`, `builder`, `reconstruction_id`, `source`, `limits`, `identity`, `pages`,
`information_architecture`, `components`, `design`, `assets`, `interactions`, `entities`, `gaps`,
`provenance_summary`, plus two additive, self-describing blocks: `analysis` (thresholds, purpose rules,
duplicate groups, conflicts, shared regions, coverage) and `entities_note`.

Where the implementation had to choose, it followed Phase 1 rather than convenience:

* pages carry `route`, `url`, `status`, `depth`, `title`, `layout`, `sections[{role, order…}]`,
  `components`, `forms`, `interactions`, `collections`, `responsive`, `screenshot`;
* `information_architecture` carries `primary_nav`, `footer_nav`, `route_tree` (plus additive
  `page_parents`);
* `design` carries `palette_roles`, `palette_raw`, `type_scale`, `font_stacks`, `spacing`-adjacent
  `radii`, `breakpoints`, `dark_mode` and the additive `shared_colours` / `page_specific_colours`;
* `assets` carries `images`, `stylesheets`, `icons`, `fonts`, with additive `font_families`: Phase 2
  reads computed `font-family` values, never `@font-face` file URLs, so `fonts` is honestly empty and
  the measured families live in `font_families` and `design.font_stacks`;
* `entities` is **empty by design**, with `entities_note` naming Phase 4's analyst as the owner. Phase 3
  has no semantic model, and emitting guessed entities would be exactly the invented content Phase 1
  forbids.

## 3. Builder behaviour

`build_spec(inspection, artifacts=())` is a single pass with no I/O, no clock and no network:

1. **Input contract** — `requested_url`, `entry_url`, `origin`, `pages` must be present, the entry
   document must have been reached, and at least one page must have been inspected. Otherwise it raises
   `SpecBuildError` with a machine-readable `reason` (`invalid_input`, `no_landing_page`, `no_pages`).
   A failed inspection is refused rather than turned into an empty specification.
2. **Deterministic ordering** — pages are sorted by URL before anything else. Crawl order depends on
   concurrency and timeouts; without this sort, "first observation wins" (asset alt text, type samples)
   and every evidence list would vary between builds. This was a real bug found by a test.
3. **Stable page identifiers** — derived from the route (`/` -> `page-root`, `/about/` -> `page-about`),
   never from crawl order, with deterministic suffixes for collisions (`/about` vs `/about/`).
4. **Facts are copied, not rebuilt** — page title, language, meta description, canonical URL, section
   roles, palette, typography, breakpoints and radii are the Phase 2 `Fact` objects, verbatim. Their
   `basis`, `confidence`, `evidence` and `note` survive into the spec unchanged, so every citation still
   points at the selector, page and computed style that produced it.
5. **New facts are always inferred** — page purpose, site purpose, layout order, and colour roles carry
   `basis: "inferred"`, a confidence, and a note naming the structural signal
   ("a table of three or more rows"). Missing information becomes `basis: "unknown"` with a note, never
   a plausible default.
6. **Identity** — title from the *landing* page (the inspected entry document), not from whichever page
   sorts first; language from the first observed `lang`; purpose derived from the distribution of page
   purposes and reported as `mixed_site` on a tie.
7. **Coverage and limitations** — `limits` copies the inspection's bounds verbatim and adds
   `pages_visited`, `pages_discovered`, `pages_skipped`, `pages_failed`, `limits_hit`; every skipped
   page, failed page, refused request and unavailable field becomes an entry in `gaps` with a reason and
   an impact sentence.
8. **Provenance** — `provenance_summary` counts observed / inferred / unknown facts, evidence coverage,
   and the inferred ratio, computed by walking the finished spec.

## 4. Cross-page analysis

Two named thresholds, emitted into `analysis.thresholds` and pinned by tests:

| Constant | Value | Meaning |
|---|---|---|
| `NAV_SIMILARITY_THRESHOLD` | 0.8 | Jaccard similarity at which two menus of the same region role join one group |
| `SHARED_TOKEN_RATIO` | 0.5 | share of reporting pages on which a colour/font counts as a global token |

Rules, all deterministic and all test-visible:

* **Shared header/footer detection** — nav regions are keyed by `(region role, link set)`. A header menu
  and a footer menu with identical links stay **two** components: the footer copy is not the header.
  Identical sets group exactly; near-identical sets merge only above 0.8, recording `similar` with the
  measured Jaccard as confidence and the threshold in the note. Dissimilar one-page menus are never
  merged into a shared component.
* **In-page anchors** — `href` values that point at a fragment of the *current* document (`#content`)
  normalise to the target `"#"`. Before this rule, per-page "Skip to content" anchors made an identical
  site-wide menu look page-specific; the shared header of python.org was consequently missed. The anchor
  stays in the component's `labels`/`link_targets` (it is an observed control) but is not an
  information-architecture destination.
* **Shared section components** — sections group by `(tag, normalized heading, child element kinds)` and
  become a component only when they appear on two or more pages, so a one-off hero is not "reusable".
* **Duplicate pages** — pages with identical title, h1 set and section headings are **reported** in
  `analysis.duplicate_groups` and never merged: distinct URLs remain distinct pages with distinct ids.
* **Conflicting observations** — the same asset URL described with different alt text or natural size on
  different pages is recorded in `analysis.conflicts` with every observation, the deterministic
  resolution ("first observation by page id is kept") and the value kept.
* **Hierarchy** — a page's parent is the page that linked it (`discovered_on`), else the nearest route
  ancestor; cycles are detected and broken deterministically. Depth anomalies are a validator warning.
* **Global vs page-specific tokens** — palette and typography aggregate across pages; a colour or font
  measured on at least half of the reporting pages is a shared token, the rest are page-specific.
* **Missing/inaccessible destinations** — internal navigation targets that are neither an inspected page
  nor recorded in `gaps` are surfaced as a validator warning; file links (`.pdf`, `.tar.xz`) are not
  missing pages.

## 5. Evidence integrity guarantees

| Guarantee | Mechanism | Test |
|---|---|---|
| No inferred value becomes observed | builder passes `basis` through; only `fact()` creates new facts and always with `BASIS_INFERRED`/`UNKNOWN` | `test_purpose_is_inferred_and_never_dressed_up_as_observed` |
| Observed facts always keep evidence | `site_inspection.model.fact` refuses an observed fact without evidence at construction | `test_facts_and_evidence_survive_the_build` |
| Evidence names a real inspected page | validator resolves every `evidence.page` against the page inventory and the source URLs | `test_evidence_points_at_a_real_inspected_page`, `test_fabricated_evidence_page_is_rejected` |
| Confidence is preserved and bounded | `fact()` rounds to 2dp and rejects outside `0..1`; validator re-checks | `test_confidence_outside_zero_to_one_is_rejected` |
| Conflicts are explicit | `analysis.conflicts` keeps every observation + the deterministic resolution | `test_conflicting_observations_are_recorded_not_resolved_silently` |
| Missing stays missing | `basis: "unknown"` with a note; no filler, no defaults | `test_missing_metadata_stays_missing` |
| Provenance cannot be overstated | validator recounts every fact in the spec and compares with `provenance_summary` | `test_overstated_provenance_is_rejected` |
| Misuse fails loudly | `fact(evidence=…)` now raises a `TypeError` naming the mistake when a confidence is passed positionally (this bit the builder once; the guard makes it self-diagnosing) | covered indirectly by every build test |

## 6. Validator rules

`validate_spec(spec)` never raises for a bad spec; it returns a `ValidationReport` whose issues carry
`severity`, a stable `code`, a `$.path` (uniform JSON-path spelling, including for fact-level errors)
and an actionable message. 70 codes across eleven groups:

* **Schema** — `schema.version`, `schema.missing_key`, `schema.pages`, `schema.page_type`,
  `schema.components_type`.
* **Pages** — `page.missing_id`, `page.invalid_id`, `page.duplicate_id`, `page.missing_url`,
  `page.duplicate_url`, `page.url_scheme`, `page.route_mismatch`, `page.sections_type`,
  `page.forms_type`, `page.foreign_origin`.
* **References** — `ref.parent_unknown`, `ref.component_unknown`, `ref.component_page_unknown`,
  `ref.duplicate_group_unknown_page`, `ref.conflict_unknown_page`.
* **Hierarchy** — `hierarchy.self_parent`, `hierarchy.cycle`, `hierarchy.depth_order`.
* **Components** — `component.missing_id`, `component.duplicate_id`, `component.duplicate_page`,
  `component.appears_on`.
* **Navigation** — `nav.missing`, `nav.type`, `nav.item_type`, `nav.missing_target`,
  `nav.item_without_evidence`, `nav.unknown_page_id`, `nav.unresolved_internal_target`, `nav.route_tree`.
* **Forms and controls** — `form.type`, `form.controls_type`, `form.control_type`, `form.control_tag`,
  `form.control_count_mismatch`, `form.empty`, `form.page_unknown`, `form.select_without_options`,
  `form.unusual_method`.
* **Facts and evidence** — `fact.basis`, `fact.observed_without_evidence`,
  `fact.inferred_without_confidence`, `fact.confidence_range`, `evidence.type`, `evidence.unknown_kind`,
  `evidence.empty_ref`, `evidence.unknown_page`, `evidence.none`.
* **Assets** — `asset.missing`, `asset.type`, `asset.entry_type`, `asset.missing_url`,
  `asset.duplicate`, `asset.unknown_page`.
* **Coverage and gaps** — `coverage.page_failure_unrecorded`, `coverage.partial_unrecorded`,
  `coverage.limited`, `coverage.blocked_requests`, `gap.type`, `gap.missing_reason`,
  `unknown.not_recorded`.
* **Provenance** — `provenance.missing`, `provenance.inconsistent`.

Errors mean "not a valid specification"; warnings mean "valid but incomplete, and here is where". A
partial inspection is a warning (`coverage.limited`) only while `gaps` records it — a limit hit with no
gap is an error.

## 7. Files added or modified

Added:

| File | Lines | Purpose |
|---|---|---|
| `site_spec/__init__.py` | 31 | public surface |
| `site_spec/normalize.py` | 146 | ids, routes, colour keys, similarity |
| `site_spec/analysis.py` | 664 | cross-page rules |
| `site_spec/builder.py` | 811 | inspection → specification |
| `site_spec/validator.py` | 582 | independent validation |
| `site_spec/report.py` | 365 | JSON / Markdown / validation artifacts |
| `site_spec/__main__.py` | 131 | CLI |
| `site_spec_tests/__init__.py` | 1 | test package |
| `site_spec_tests/fixtures.py` | 413 | in-memory Phase 2-shaped fixtures |
| `test_site_spec.py` | 674 | 58 tests |
| `WEBSITE_SPEC_PHASE3.md` | this file | report |

Modified (one line of shared code, no behaviour change for valid callers):

* `site_inspection/model.py` — `fact()` now rejects a non-list `evidence` argument with a `TypeError`
  that names the mistake, instead of failing later inside `dict()`.

Regenerated (Phase 2 inspection inputs untouched; new sibling directories only):

* `f22_audit/python.org/spec/{website_spec.json,website_spec.md,validation.json}`
* `f22_audit/mozilla.org/spec/…`
* `f22_audit/live_python/{inspection/,spec/…}` (fresh crawl, 3 pages)
* `f22_audit/live_mozilla/{inspection/,spec/…}` (fresh crawl, 2 pages)

Not modified: the Planner, the Orchestrator, any agent, any Phase 1 or Phase 2 artifact, any inspection
result. No commits were made.

## 8. Automated test results

```
venv/Scripts/python.exe -m unittest test_site_spec        -> Ran 58 tests ... OK
venv/Scripts/python.exe -m unittest test_site_inspection test_site_spec test_router
                                                         -> Ran 149 tests in 23.8s ... OK
```

Coverage of the Phase 3 test list, one test class per concern:

| Requirement | Tests |
|---|---|
| Single-page websites | `SinglePageTests` (3): valid spec, no fabricated cross-page components, identity from the page |
| Multi-page websites | `MultiPageTests` (11): every page represented once, shared header/footer, primary vs footer nav, target resolution, evidence, hierarchy, route tree, tokens, fact integrity, landing-page title |
| Repeated shared layouts | `test_shared_header_and_footer_are_detected`, `test_nearly_identical_menus_merge_and_record_their_similarity`, `test_per_page_anchor_links_do_not_split_a_shared_menu` |
| Different page layouts | `LayoutTests` (3): no shared components, layout order recorded as inferred |
| Missing metadata | `test_missing_metadata_stays_missing` |
| Conflicting observations | `test_conflicting_observations_are_recorded_not_resolved_silently` |
| Broken internal links | `test_broken_internal_link_is_a_warning`, `…_is_silent_when_a_gap_records_it`, `test_file_link_is_not_a_missing_page` |
| Duplicate pages | `test_duplicate_pages_are_reported_not_merged` |
| Missing evidence | `test_observed_fact_without_evidence_is_rejected` |
| Fabricated evidence | `test_fabricated_evidence_page_is_rejected`, `test_unknown_evidence_kind_is_rejected` |
| Inferred vs observed | `test_inferred_fact_without_confidence_is_rejected`, `test_confidence_outside_zero_to_one_is_rejected`, `test_purpose_is_inferred…` |
| Invalid page references | `test_invalid_page_references_are_rejected`, `test_page_route_must_match_its_url`, `test_duplicate_page_ids_are_rejected` |
| Partial inspection failures | `MetadataTests` (4) + `test_a_limit_hit_without_any_gap_is_an_error` |
| Stable deterministic output | `DeterminismTests` (4) + `PersistenceTests.test_artifacts_are_written_and_reproducible` |
| Persistence and reporting | `PersistenceTests` (5), including a Markdown title containing `|` |

Three failures found by these tests were fixed in the implementation, not in the tests: input page order
changed the output (fixed by sorting pages), fact-level validation paths lacked the `$.` prefix (fixed),
and a Markdown table row broke on a page title containing a pipe (fixed).

## 9. Real-site end-to-end results

Two archived crawl configurations plus two fresh crawls, all from the real Phase 2 inspector:

| Input | Pages | Components | Gaps | Facts observed/inferred | Validation | Rebuild identical |
|---|---|---|---|---|---|---|
| `f22_audit/python.org/inspection.json` | 4 | 7 | 110 | 21 / 78 | valid, 0 errors, 9 warnings | yes (json+md+validation) |
| `f22_audit/mozilla.org/inspection.json` | 4 | 2 | 131 | 22 / 137 | valid, 0 errors, 4 warnings | yes |
| live `https://www.python.org/` (3 pages, depth 1) | 3 | 4 | 87 | 17 / 58 | valid, 0 errors, 9 warnings | yes |
| live `https://www.mozilla.org/en-US/` (2 pages, depth 1) | 2 | 2 | 67 | 15 / 76 | valid, 0 errors, 4 warnings | yes |

Checked per dataset:

* **Every discovered page is represented** — `set(inspection.pages[url]) == set(spec.pages[url])` for all
  four (with failed pages excluded from both sides and recorded as `page_failed` gaps).
* **Every observed fact retains evidence** — `evidence_ratio = 1.0` on all four; a walk of the spec found
  zero evidence items naming a page outside the inventory.
* **Shared components identified correctly** — python.org: one footer navigation on 4/4 pages and a
  9-link utility navigation on 4/4 (`Python`, `Community`, `Jobs`, `PSF`, `Docs`, `PyPI`); the 30-link
  header menu lands as one identical pair of pages plus one pair measured at Jaccard 0.871, because its
  link sets genuinely differ per page — reported as `similar` with that number rather than merged or
  hidden. mozilla.org: one primary (23-link) and one footer (30-link) navigation on 4/4 pages.
* **Page relationships valid** — `route_tree` and `page_parents` validate with no `ref.parent_unknown`,
  `hierarchy.cycle` or `hierarchy.depth_order` issue.
* **JSON passes the validator** — 0 errors everywhere; the only warnings are `coverage.limited` (the
  crawler stopped at its page budget) and `nav.unresolved_internal_target` for destinations that were
  seen as links but never inspected (e.g. `/doc/`, `/about/legal/`), which is exactly the honest reading
  of a depth-limited crawl.
* **Repeated builds are byte-identical** — `cmp` over `website_spec.json`, `website_spec.md` and
  `validation.json` for all four datasets, including rebuilding a live crawl from its stored
  `inspection.json`.

## 10. Known limitations

1. **Page purpose is structural, not semantic.** `form` / `listing` / `navigation_hub` / `content` come
   from control counts, table rows and body text length. A homepage with a large search-and-signup form
   can be labelled `form` at confidence 0.5. The vocabulary is deliberately flat and shipped in
   `analysis.purpose_rules`; meaning is Phase 4's job.
2. **The crawl finds pages, not behaviour.** Every interactive state — menus opening, tabs, validation,
   submitted forms, authenticated areas — is unobserved and listed under `interactions.unobserved`.
3. **Navigation grouping compares link sets only.** A menu that is visually restyled per section but
   links to the same pages is reported as one identical component; layout variants are not modelled.
4. **A menu with genuinely different links per page splits.** python.org's header menu lands as one
   identical pair and one `similar` pair (Jaccard 0.871) instead of one group of four; the similarity is
   recorded, but the reader has to combine them.
5. **Asset alt-text conflicts keep the first observation.** Recorded, never silently dropped, but the
   "kept" value is a rule, not a judgement.
6. **Depth-limited discovery is incomplete in a systematic way.** Links found *on* a depth-limited page
   are not enqueued by Phase 2, so they appear in neither the page list nor `gaps`; the validator reports
   them as unresolved internal targets instead. This is a Phase 2 bookkeeping nuance, not a Phase 3 bug,
   and it is visible rather than hidden.
7. **`limits.pages_discovered` is approximated** as visited + skipped, because Phase 2 does not emit a
   distinct discovered count.
8. **No responsive or visual modelling.** Breakpoints are copied as CSSOM media conditions; nothing is
   inferred about layout at those widths (only the two viewports Phase 2 renders).
9. **Entities are empty by design**, so the Phase 4 projection has nothing to consume from this artifact
   yet.

## 11. Final verdict

**READY for WebsiteSpec generation.**

Real inspection results — two archived crawls and two fresh crawls of python.org and mozilla.org, up to
four pages each — are transformed into complete, schema-conformant, evidence-backed `WebsiteSpec`
artifacts: every inspected page represented, every observed fact carrying resolvable evidence, shared
navigation and design tokens identified by documented and tested rules, internal relationships valid,
zero validation errors, and byte-identical output on rebuild. The validator judges a specification
independently of the code that produced it, and rejects fabricated evidence, overstated provenance,
dangling references, cycles and undocumented partial failures.

The next step (not attempted here, and explicitly out of scope) is consuming `entities` and `pages` in
the Planner; that requires Phase 4's analyst, because this phase deliberately emits no semantic model.
