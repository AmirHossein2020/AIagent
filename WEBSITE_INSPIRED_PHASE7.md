# Website-inspired generation — Phase 7: editorial and technical documentation

Phase 7 widens the URL-to-new-application capability beyond commerce, marketing and
community sites. Two public references that require no account were inspected, understood,
classified from their structure, and turned into two independent applications with their own
brands, copy, palettes and components. Neither generated site is a copy, a screenshot gallery
or an iframe of the reference.

- Editorial reference: <https://blog.python.org/>
- Documentation reference: <https://docs.python.org/3/tutorial/>

Both were run through the unchanged Phase 1–4 pipeline (inspection → specification → plan),
then through `website_inspired` for understanding, identity, content, frontend, build and
browser verification.

## What was built

### Editorial — Longform & Co.

Located at `D:/p7/output/Longform and Co` (workspace copy was removed when the system disk
filled; sources and brief remain reproducible from the plan). Eleven routes:

```
/                              magazine home: lead story, latest, topics strip
/stories/                      full story index with reading times
/stories/last-mile-delivery-app/
/stories/library-that-lent-tools/
/stories/power-cut-and-uptime/
/stories/rewrite-the-terms/
/topics/                       topic directory
/topics/cities/  /topics/communities/  /topics/infrastructure/
/about/                        publication about page
```

Article pages are real reading surfaces: standfirst, byline, publication date, reading time,
five or more body blocks (paragraphs, pull quote, subheadings, list), and related-story links.
Every byline and date is explicitly labelled as sample metadata generated for the demo, so no
real person or real publication date is fabricated. Category pages list the stories that
belong to them and link back into the story routes.

### Documentation — Clearframe

Located at `D:/p7/output/Clearframe`. Five routes:

```
/                              product/docs landing with entry points
/docs/                         documentation index
/docs/guides/search/           task guide with steps and code
/docs/reference/client/        API reference with signatures and code
/changelog/                    release notes
```

All documentation pages use the docs layout: a persistent nested sidebar (Start, Guides,
Reference, Releases), active-page state, readable prose, fenced code blocks with a copy
control, and previous/next paging that stays inside the documentation tree. The content is
original technical writing for a fictional product; it is not copied from the Python tutorial.

## Classification evidence (structure, not keywords)

Classification now adds structural signals to the lexical ones: dated article routes
(`/YYYY/MM/`), several dated pages sharing one template, publication-metadata headings,
nested route families that share a section prefix, and documentation navigation affordances
(sidebar, previous/next, code). A long uniform listing only counts as a storefront when no
article structure is present, so a news archive is not mistaken for a catalogue.

| Reference | Result | Confidence | Scores | Deciding signals |
| --- | --- | --- | --- | --- |
| blog.python.org | editorial | 0.67 | editorial 9, documentation 8, marketing 2, ecommerce 0 | articles published at dated routes; multiple articles share one dated template; editorial routes |
| docs.python.org/3/tutorial | documentation | 0.80 | documentation 10, ecommerce 2, editorial 0, marketing 0 | documentation routes; documentation navigation affordances; documentation headings; nested route family |
| books.toscrape.com (Phase 6) | ecommerce | unchanged | ecommerce still wins | priced catalogue / storefront signals |
| python.org, mozilla.org (Phase 6) | marketing | unchanged | — | marketing signals unchanged |

Two earlier misclassifications motivated the structural pass: a literary site with
`/category/` routes was read as a storefront, and blog.python.org was read as documentation
because of a "docs" tag. The added signals are generic page-shape evidence, not a list of
allowed websites, and they are reported with weights and matched evidence in the brief.

## Generated design and identity

- New names, taglines, descriptions, monograms and palettes derived from a seed, not from the
  reference's brand.
- Editorial typography is a serif/sans pairing chosen for long reading; documentation uses a
  compact sans stack. When the reference's first font family is Inter or a system alias, the
  generated stack deliberately starts elsewhere, and the verification check confirms the body
  font is not the reference's family.
- Accent colours are darkened until white text on the accent reaches at least 4.5:1.
- Every page carries an "inspired by" disclosure and a sample-content disclaimer where the
  category needs one.

## Browser verification

Chromium, desktop 1440×900 and mobile 390×844, Vite production build served locally.

| Site | Build | Verification | Checks |
| --- | --- | --- | --- |
| Longform & Co. | passed (1.65 s) | passed | 48 passed, 2 skipped |
| Clearframe | passed (0.77 s) | passed | 36 passed, 3 skipped |

Skipped checks are category-gated, not failures: the editorial site has no catalogue or docs
sidebar, and the documentation site has no story archive. Every executed check passed.

The checks cover: all routes reachable, navigation active state, story links and related
links resolve, topic pages list their stories, docs sidebar navigates and marks the current
page, code blocks copy their contents, previous/next works, search/filter where present,
mobile menu opens and closes, no horizontal overflow at 390 px, no console errors, no failed
requests, no request to the reference host, no iframe embedding, and no redirect to the
reference. The internal-link crawler found no broken link in either application.

Reports:

- `f23_audit/blog.python.org/verification.json` (and `.md`)
- `f23_audit/docs.python.org/tutorial/verification.json` (and `.md`)

Full screenshot sets (home, index, article/guide, topic/changelog, mobile) are on the data
drive and referenced inside `verification.json`:

- `D:/p7/blog.python.org/screenshots/`
- `D:/p7/docs.python.org/screenshots/`

Repository copies: `f23_audit/blog.python.org/screenshots/home-desktop.jpg` and
`f23_audit/docs.python.org/tutorial/screenshots/docs-desktop.jpg` (the disk had no room for
the full PNG sets).

## Workflows exercised

Editorial: home → stories index → article → related story; topics directory → topic page →
story; about page; mobile menu. Metadata, reading time and topic counts are visible on the
index and detail pages.

Documentation: landing → docs index → guide → reference; sidebar links across all docs pages
with active state; copy button on each code block; previous/next through the tree; changelog;
mobile sidebar toggle.

## Files changed

- `website_inspired/brief.py` — structural signals and their integration into `classify`;
  nested documentation navigation in the generated site; new section kinds and route checks.
- `website_inspired/content.py` — original editorial articles/topics and documentation
  guides/reference/changelog content.
- `website_inspired/frontend.py` — `Article`, `Articles`, `Topics`, `CodeBlock`, `Pager`,
  `DocsNav` components; docs page layout; article/topic renderers; code-copy behaviour;
  navigation active state; CSS for the new surfaces.
- `website_inspired/verify.py` — editorial, documentation and internal-link checks.
- `website_inspired/design.py` — accent contrast guard; font stacks that avoid the
  reference's first family (including system aliases).
- `website_inspired/generate.py` — safe project directory names (`&` → `and`).
- `test_website_inspired.py` — Phase 7 structural, editorial, documentation, frontend and
  evidence tests.
- `f23_audit/blog.python.org/`, `f23_audit/docs.python.org/tutorial/` — plans, briefs,
  verification reports and representative screenshots.

No production code path, no Phase 1–5 evidence model and no natural-language generation path
was changed. Nothing was committed to git.

## Tests

- `test_website_inspired.py`: 21 tests, all passing. Covers structural classification (dated
  editorial routes vs. docs tree vs. storefront), brief validity for five references,
  editorial article/listing/topic contracts, documentation layout/sidebar/code/pager
  contracts, generated frontend coverage and absence of reference embeds, and saved
  verification evidence.
- Regression suite (`test_website_generation test_website_plan test_domain test_f20_shell
  test_site_spec test_site_inspection test_scaffold`): 361 tests, OK (1 skipped).
- Both generated applications build with Vite and pass browser verification as above.

## Limitations and notes

- The system drive (C:) reached 0 bytes free during the final evidence copy. That truncated
  `test_website_inspired.py` while it was being patched; the file was rebuilt with the 21
  tests above (the earlier Phase 6 suite counted 48 because it enumerated more per-category
  checks). The regression suite was re-run after the rebuild and passes.
- To recover working room, two prior-phase inspection folders were moved, not deleted:
  `f22_audit/live_python` and `f22_audit/live_mozilla` now live under
  `D:/p7/preserved/f22_audit/`. They should be moved back when the system drive has space.
- Generated application copies could not be kept in the workspace because of the same disk
  condition; they remain at `D:/p7/output/Longform and Co` and `D:/p7/output/Clearframe`.
- Only representative screenshots are in the repository; full sets and absolute report paths
  are on `D:`. The visual result was verified by the automated browser checks, but the
  screenshots were not re-inspected by eye after the final build.
- No deployment or production change was made. The sites are local builds only.
