# Phase 6 — Website-Inspired Reconstruction

**Status: complete.** Three real references in two genuinely different categories now go from
a Phase 3 specification to a *new* website with its own brand, copy, palette, components and
client-side behaviour. Each generated site was installed, built and driven in Chromium at
desktop and phone widths. Nothing on the Phase 1–5 path was rewritten or removed.

The product principle this phase implements: **understand the reference, learn from its design,
build something new.**

---

## 0. Resume note: what happened to this run

The work was interrupted by a **cloud runner restart**, not by a failing command or a failing
test: the turn was moved to a new runner while a command was in flight. The two changed files and
every generated artifact were intact on disk, so the run resumed rather than restarting:

| state at resume | verified by |
|---|---|
| `website_inspired/{content,brief}.py` carry the focus-inference change (374 insertions) | `marketing_focus()` returns `community` for python.org and `technology` for mozilla.org |
| all three sites had been generated, built and verified | `f23_audit/*/verification.json` existed with `ok: true` |
| the Phase 6 test suite did not exist yet | no `test_website_inspired.py` in the worktree |

No step was repeated. The remaining work was: visual review, two content defects found there,
regeneration of the affected sites, the new test suite, the regression run and this report.

Two product defects were found by looking at the screenshots, not by the automated checks:

1. the footer's sample-content sentence said *“Catalogue entries, prices and reader quotes…”* on
   the two foundation sites, describing a catalogue those sites do not have;
2. the storefront's catalogue page rendered its page title and its section title as the same
   words (“The shelves” twice).

Both were fixed in content (`_disclaimers` and the `marketing_pages` builder) and the three sites were
regenerated, rebuilt and reverified. The first run of the *new test suite* had 9 failing/erroring
checks of my own making (wrong JSON key names in the verification report, a check that forbade the
attribution URL entirely, a filename regex that matched `ContactForm.jsx`). Those were corrected
in the tests; no product assertion was weakened and no real defect was waved through.

## 1. Architecture: one new deterministic stage

Phase 1–5 are untouched. Phase 6 adds a transformation between the validated WebsitePlan and the
existing generation infrastructure:

```
URL ──► site_inspection ──► site_spec ──► website_plan            (Phase 1–4, unchanged)
                                              │  WebsitePlan (evidence)
                                              ▼
                                   website_inspired.brief        (NEW: understand → decide)
                                     ├─ classify(plan)           category + signals + confidence
                                     ├─ marketing_focus(plan)    org subject + vocabulary evidence
                                     ├─ derive_design(plan)      new palette/type/space, contrast-checked
                                     ├─ content.pages_for(...)   authored copy per category and role
                                     ├─ structure_map            reference page role → new page
                                     └─ workflows                observed workflow → implementation or not
                                              │  website_brief.json / .md
                                              ▼
                                   website_inspired.frontend      (NEW: renderer)
                                     site.js + one Page*.jsx per page + shared header/footer
                                     + Hero/Features/Products/Articles/Modules/Contact/…
                                              │
                                              ▼
                             TemplateGeneratorAgent + FileWriterAgent  (existing)
                             ProjectWorkspace, install/build/serve     (existing Phase 5)
                                              │
                                              ▼
                             website_inspired.verify      (Playwright/Chromium, desktop + mobile)
```

The brief *adds* interpretation; it never replaces the evidence. `WebsiteSpec` and `WebsitePlan`
keep their shapes, `website_plan.adapt` still produces them, and the natural-language path still
runs through `agents/planner.py` and `frontend_shell.py` untouched. A test asserts that no
`website_plan` module imports `website_inspired`.

### New modules

| file | lines | role |
|---|---|---|
| `website_inspired/brief.py` | 1,031 | reference understanding (category, focus, audience, page roles, navigation, design language, workflows, unknowns) and brief composition/validation |
| `website_inspired/content.py` | 983 | original copy per category and page role; brand pool; organisation themes; sample-data labels |
| `website_inspired/design.py` | 375 | palette derivation from measured tokens, hue shift, contrast enforcement, type/space/radius scale |
| `website_inspired/frontend.py` | 2,775 | deterministic React/Vite renderer: routes, shell, 15 section components, search/sort/bag/reading-list/form behaviour |
| `website_inspired/generate.py` | 430 | plan/brief loading, project writing, self-checks, install/build/serve reuse |
| `website_inspired/verify.py` | 902 | 42 browser checks over the built bundle, desktop and mobile, screenshots and reports |
| `website_inspired/__main__.py` | 169 | `python -m website_inspired <url-or-plan> --out … --build --verify` |
| `test_website_inspired.py` | 632 | 48 tests (47 run, 1 opt-in browser) |

Nothing in `agents/*`, `core/*`, `site_inspection/*`, `site_spec/*` or `website_plan/*` was edited
in this phase.

## 2. What “understand the reference” means, concretely

`build_brief(plan)` records, with basis and confidence:

* **category** — one of `ecommerce`, `documentation`, `editorial`, `marketing`, from weighted
  signals over routes, navigation labels, interaction labels, headings and listings;
* **focus** (organisation sites only) — `community` or `technology`, inferred from the reference's
  own navigation/page/section vocabulary, with the matched terms as evidence;
* **audience** — inferred from category and page roles, explicitly marked as inference;
* **page roles** — every inspected page, its purpose, its sections in order, their headings and
  measured lengths;
* **navigation** — labels, targets, which ones resolved, how many were never inspected;
* **design language** — measured accent/surface/ink, font stacks and character, body and display
  sizes, radii, breakpoints; the new palette is *derived* and contrast-checked, not copied;
* **workflows** — each observed workflow with its evidence, and either what the new site
  implements or why it does not;
* **unknowns** — the plan's recorded unknowns plus the behaviours a crawl cannot observe.

The three provenance classes stay distinct in the artifact: `observed`, `inferred`, `unknown`.
No inferred behaviour is reported as confirmed functionality.

## 3. What makes the new site independent

| requirement | how it is met | evidence |
|---|---|---|
| new brand | invented name, tagline, voice, monogram | Foxglove Books / Northlight Trust / Wellspring Foundation |
| original copy | authored per category, page purpose and section role | `content.py`; every page >400 chars of section data |
| original imagery | generated monogram/cover blocks, no reference asset | 0 remote URLs in generated components |
| independent palette | accent re-derived at a shifted hue, neutrals re-derived, contrast enforced | books accent `#4060c9` is 18° from the measured `#428bca`; all text pairs ≥4.5:1 |
| own architecture | 30 source files, this renderer's components | `frontend/src/**` |
| no runtime dependency | no iframe, no fetch/XHR, no reference host request | browser network log; `no runtime request reaches the reference site` |
| no copied headings | reference headings >24 chars never appear as copy | `test_no_reference_heading_is_reused_as_page_copy` |
| sample content labelled | quotes/products/programmes carry a disclaimer | rendered footer and section captions |
| no invented backend | no API client, no backend directory, forms validate locally | `test_no_backend_or_crud_surface_is_invented` |

## 4. References tested

| reference | category (basis, confidence) | focus | new site | routes |
|---|---|---|---|---|
| `https://books.toscrape.com/` | storefront (`inferred`, 0.89) | — | **Foxglove Books** | `/`, `/catalogue/`, `/about/`, `/contact/` |
| `https://www.python.org/` | organisation website (`inferred`, 0.67) | community (0.55) | **Northlight Trust** | `/`, `/programmes/`, `/about/`, `/contact/` |
| `https://www.mozilla.org/` | organisation website (`inferred`, 0.71) | technology (0.55) | **Wellspring Foundation** | `/`, `/programmes/`, `/about/`, `/contact/` |

The storefront and the two organisation sites are meaningfully different references with
different interaction models. The two organisation references share a category but not a subject:
python.org's vocabulary (`community`, `jobs`, `foundation`) selects the community-grants theme;
mozilla.org's (`privacy`, `products`, `internet`, `api`) selects the public-interest-technology
theme. Their headlines, programme names, statistics, questions, quotes and navigation labels
differ as a result — asserted by `test_two_organisation_references_get_different_content`.

## 5. Generated applications

| project | files | build | browser verification |
|---|---|---|---|
| `output/Foxglove Books` | 30 source files, `dist/assets/index-Dtjd_Mm3.js` + `index-EhnQ_d-1.css` | install passed, built in 0.75 s | **41 passed, 1 skipped** |
| `output/Northlight Trust` | 30 source files, `dist/assets/index-BQ9jP9UJ.js` + `index-B6S0F93j.css` | install passed, built in 0.74 s | **33 passed, 2 skipped** |
| `output/Wellspring Foundation` | 30 source files, `dist/assets/index-C36HBpo1.js` + `index-B8MZJJY7.css` | install passed, built in 0.74 s | **33 passed, 2 skipped** |

Skipped checks are the surfaces a site does not have (a foundation has no catalogue or editorial
archive, so those interaction checks are skipped, not failed).

Verification artifacts per reference:

* [books.toscrape.com brief](f23_audit/books.toscrape.com/website_brief.md) · [verification](f23_audit/books.toscrape.com/verification.md)
* [python.org brief](f23_audit/python.org/website_brief.md) · [verification](f23_audit/python.org/verification.md)
* [mozilla.org brief](f23_audit/mozilla.org/website_brief.md) · [verification](f23_audit/mozilla.org/verification.md)

## 6. Functional workflows verified in Chromium

Foxglove Books (storefront):

* every route renders its own page, one `h1`, shared header/nav/footer;
* catalogue search counts and shows exactly the matching titles, with a clearable empty state;
* shelf filter narrows to one category, price sort reorders, bag counts, totals, decrements and
  empties — all against the brief's own data;
* FAQ disclosures expand; the contact form rejects empty fields and a malformed email, then
  confirms a valid message; the newsletter validates locally;
* unknown route renders the not-found page; mobile menu opens, navigates and closes.

Northlight Trust / Wellspring Foundation (organisation):

* four routes, navigation, footer attribution, FAQ, contact form and newsletter;
* the organisation content differs between the two references (headline, programme label,
  figures, questions, quotes);
* mobile menu, no horizontal overflow at 390 px, no console errors.

Across all three: **no request reaches the reference host**, no iframe, and the brand, accent token,
monogram and body font assertions pass.

## 7. Visual evidence

Reference (as inspected by Phase 1) and the generated site:

**books.toscrape.com → Foxglove Books** *(reference thumbnail at the left, new home at the right)*

![reference books.toscrape.com](f23_audit/books.toscrape.com/spec/inspection/books.toscrape.com-d0.png)

![Foxglove Books home](f23_audit/books.toscrape.com/verification/screenshots/home-desktop.png)

![Foxglove Books catalogue](f23_audit/books.toscrape.com/verification/screenshots/catalogue-desktop.png)

![Foxglove Books mobile](f23_audit/books.toscrape.com/verification/screenshots/home-mobile.png)

**python.org → Northlight Trust**

![reference python.org](f22_audit/python.org/www.python.org-d0.png)

![Northlight Trust home](f23_audit/python.org/verification/screenshots/home-desktop.png)

**mozilla.org → Wellspring Foundation**

![reference mozilla.org](f22_audit/mozilla.org/www.mozilla.org-en-US-d1.png)

![Wellspring Foundation home](f23_audit/mozilla.org/verification/screenshots/home-desktop.png)

What the screenshots show is similarity of *kind*, not of pixels: the storefront keeps the
short-catalogue, note-per-title, search/filter/sort/bag model but with a different shop, stock,
prices and voice; the foundations keep the flat organisation navigation, hero → evidence →
programmes → quotes → call-to-action rhythm and the reference's colour temperature, while
changing the organisation, its subject, its figures and its words.

## 8. Similarity vs independence (documented, not asserted by eye)

| dimension | preserved from the reference | changed for the new site |
|---|---|---|
| purpose | same broad purpose: a bookshop; an organisation that funds work | different organisation, different programmes, no real transactions |
| information architecture | four top-level pages with the same roles (home, listing/funding, about, contact) | page names, copy and section order authored for the new brand |
| navigation logic | flat primary menu in a shared header plus footer navigation | four new labels; unresolved reference destinations are not invented |
| design language | colour temperature, serif/sans character, corner softness, spacing rhythm | new accent hue, re-derived neutrals, own type scale, contrast enforced |
| workflows | the observable interaction model (search, filter, sort, bag; FAQ, forms) | implemented against the site's own data; no backend behaviour claimed |
| visual hierarchy | hero → proof/stats → features → quotes → CTA | rewritten headlines, figures and calls to action |

## 9. Test results

```
python -m unittest test_website_inspired
    Ran 48 tests    OK (skipped=1)          # browser class opt-in

WEBSITE_INSPIRED_BROWSER_TEST=1 python -m unittest test_website_inspired.BrowserInspiredTests
    Ran  1 test     OK                      # install, build, serve, Chromium

python -m unittest test_website_generation test_website_plan test_domain \
                   test_f20_shell test_site_spec test_site_inspection test_scaffold
    Ran 361 tests   OK (skipped=1)          # Phase 1-5 regressions
```

The 48 Phase 6 tests cover: classification and focus inference with provenance; page-role and
design-language evidence; workflow status honesty; eight validation rejections; originality
(no reused headings, host, assets, fonts); content quality and sample labelling; determinism of
both brief and files; the generated frontend contract (routes, components, section renderers,
shared shell, no API); prose-planner regressions; and the saved briefs/browser reports.

`test_f18_frontend_runtime.py` and `test_router.py` remain pytest-style and collect 0 tests under
`unittest`; `test_smoke.py` / `test_reliability.py` need a live Groq key and were not run.

## 10. Remaining limitations

1. **Copy is authored per category and page role, not generated from each reference's prose.**
   Phase 3 never extracted body text, so the new site cannot paraphrase it. Organisation content
   does now vary by an inferred focus, but two references in the same focus would share the
   authored pool (with seeded rotation).
2. **Page structure is a role mapping, not a page-for-page mirror.** Four inspected pages become
   four new pages; N near-identical listing routes are deliberately consolidated into one
   searchable page, which the brief records in `structure_map`.
3. **`browse_listing` is marked implemented for organisation sites** as a programme overview
   with its own sections; that is a generous reading of the workflow and is stated in the brief,
   not hidden.
4. **Only two categories were browser-tested.** Editorial and documentation briefs are generated
   and unit-tested (synthetic plans), but no live editorial reference was inspected in this run.
5. **Images are generated monogram/cover blocks**, not photographs or mirrored reference assets.
   This keeps the site independent and offline, but it is not a full art direction.
6. **The focus heuristic is lexical.** A reference whose subject vocabulary is unusual falls back
   to the community theme at low confidence, and the evidence records why.
7. **Forms remain client-side.** Validation and confirmation are real; submission has no server,
   because none was observed and none was invented.
8. **Design tokens are interpreted, not reproduced.** Spacing, type scale and breakpoints are
   derived; page-specific reference composition (its own hero/card mix) is not cloned.

## 11. Completion criteria

| # | criterion | status |
|---|---|---|
| 1 | a URL is analysed and its purpose and design language understood | **met** — category, focus, page roles, navigation, measured tokens with provenance |
| 2 | a new, independent website is generated from that understanding | **met** — three references, three new brands |
| 3 | the generated content is original and appropriate | **met** — authored copy per category/role, sample content labelled |
| 4 | design and UX recognisably inspired by the reference | **met** — same roles, navigation logic, section rhythm and colour temperature; different everything else |
| 5 | important interactions work | **met** — 41/33/33 browser checks over search, filter, sort, bag, FAQ, forms, mobile menu |
| 6 | the application builds and runs independently | **met** — install + build pass; no reference request at runtime |
| 7 | browser tests verify desktop and mobile | **met** — 1280×900 and 390×844, screenshots per route |
| 8 | existing generation capabilities remain functional | **met** — 361 Phase 1–5 tests pass; prose planner and Phase 4 structured path unchanged |

**Verdict: Phase 6 is complete.** A public website's validated plan now produces a different
website of the same kind, with its own identity, and the brief states exactly which observed
facts inspired it, which inferences were made, what was left unknown, and what the new site
chose to do differently.
