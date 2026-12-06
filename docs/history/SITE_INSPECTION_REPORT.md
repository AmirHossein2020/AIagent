# Website Reconstruction — Phase 2: Inspection Core

**Status:** implemented and verified. `site_inspection/` turns a public URL into bounded,
evidence-backed observations plus screenshots. It does not generate applications: the Planner,
Architect, Generators, Validator, Smoke tester and Orchestrator were not modified, and no
generation code imports this package.

**Verdict: READY for the inspection core**, with the limitations stated in §10 — the most important
being that nothing consumes the observations yet (that is Phase 5) and that section roles and
rendering classification are *inferred*, never presented as observed.

---

## 0. The measurement that shaped the security design

Before writing the guard I measured whether Playwright request interception can stop a document
redirect. It cannot:

```
A: 302 Location: http://127.0.0.1:<B>/secret
route handler saw:  document  http://127.0.0.1:<A>/r
                    document  http://127.0.0.1:<A>/sub
                    image     http://127.0.0.1:<B>/img.png     ← subresource WAS intercepted
B server hits:      ['/secret']                              ← the redirect target WAS contacted
navigation result:  nav_status 200, nav_url http://127.0.0.1:<B>/secret
```

(`f22_audit/pw_redirect_probe.py`, output reproduced above.)

Consequence, and the reason this package fetches its own documents:

* **documents are never fetched by the browser.** `transport.DocumentFetcher` resolves the host,
  validates every address, opens the socket **to that address** (host name used for TLS SNI and the
  `Host` header), follows redirects itself and validates each hop *before connecting*. The bytes are
  then handed to the browser with `route.fulfill`, so the browser performs no document request at
  all — which also removes the rebinding window for page loads;
* **subresources are proxied** with `route.fetch(max_redirects=0)`: every redirect destination is
  validated before the browser is allowed to follow it, and anything that cannot be validated is
  aborted rather than continued.

---

## 1. Architecture and module responsibilities

```
URL ──► urls.UrlGuard ──► transport.DocumentFetcher ──► robots.RobotsCache ──► frontier.Frontier
              │                     │                          │                    │
              │                     └── guarded, pinned GETs   │                    │
              ▼                                                ▼                    ▼
        guard.BrowserGuard ◄── context.route("**/*") ── inspector.InspectSession ──► extract.PAGE_FACTS_JS
              │                                                │
              └──────────── blocked / failed records ──────────┴──► model.PageRecord + Fact/Evidence
                                                                        │
                                                                        ▼
                                                            runner.inspect_site → model.InspectionResult
                                                                        │
                                                                        ▼
                                                          report.to_markdown / to_json
```

| Module | Lines | Responsibility |
|---|---|---|
| `site_inspection/urls.py` | 486 | `canonicalize()` (fragment stripped, trailing slash preserved, dot segments resolved, IDNA, default port elided), `AddressPolicy`, `is_address_allowed()`, `Resolver`, `UrlGuard` (verdict + rebinding detector + denial log) |
| `site_inspection/transport.py` | 226 | `DocumentFetcher`: address-pinned GET, manual redirect loop with per-hop validation, size/time limits, gzip/deflate decoding, `FetchFailed` reasons |
| `site_inspection/guard.py` | 244 | `BrowserGuard`: route handler; fulfils documents from the fetcher; proxies subresources without auto-redirects; records every refusal and failure |
| `site_inspection/robots.py` | 276 | robots.txt retrieval through the guarded fetcher; RFC 9309 grouping, longest-match rules, `*`/`$` support, status policy |
| `site_inspection/frontier.py` | 151 | bounded BFS, canonical dedupe, origin scope, depth/page budgets, machine-readable skip records, `refuse()` for nofollow |
| `site_inspection/extract.py` | 938 | the in-page payload (`PAGE_FACTS_JS`) and its assembly into a `PageRecord` with Fact/Evidence wrapping |
| `site_inspection/inspector.py` | 239 | per-page session: navigation budget from the deadline, settle, extraction, mobile measurement, screenshot, degradation to `PageRecord.error` |
| `site_inspection/model.py` | 314 | `Fact`/`Evidence` constructors that reject dishonest claims, `PageRecord`, `SkipRecord`, `BlockedRecord`, `InspectionResult` (summary, coverage, `evidence_problems()`) |
| `site_inspection/runner.py` | 248 | `inspect_site()`: entry validation → landing fetch → origin anchor → robots → browser → crawl loop → result |
| `site_inspection/report.py` | 266 | JSON and Markdown reports (pages, skips by reason, blocked by reason, evidence integrity) |
| `site_inspection/limits.py` | 122 | `InspectionLimits` with safe defaults and `validated()` clamping/reporting |
| `site_inspection/__main__.py` | 102 | `python -m site_inspection <url>` CLI |
| `site_inspection/__init__.py` | 47 | public API re-exports |

Reuse of existing infrastructure is limited to **one** call: `f19_browser.browser.browser_context`
(`site_inspection/runner.py`), which owns browser launch/teardown and prefers the system Edge/Chrome.
No browser lifecycle or process management was duplicated. F19's `UISession`, its selectors and its
field-contract assertions were deliberately **not** reused: they assert against *our own* generated
shell's DOM and would have required the inspected site to look like our output.

---

## 2. Files added or modified

**Added (all new; `git status` shows only untracked paths):**

```
site_inspection/__init__.py        __main__.py        limits.py       urls.py
site_inspection/transport.py       guard.py           robots.py       frontier.py
site_inspection/extract.py         inspector.py       model.py        runner.py
site_inspection/report.py
site_inspection_tests/__init__.py  site_inspection_tests/fixtures.py
test_site_inspection.py
f22_audit/pw_redirect_probe.py                          (measurement, §0)
f22_audit/python.org/{inspection.json,inspection.md,*.png}
f22_audit/mozilla.org/{inspection.json,inspection.md,*.png}
SITE_INSPECTION_REPORT.md                               (this report)
```

**Modified: none.** `agents/`, `core/`, `f19_browser/`, `main.py` and every F17–F21 artifact are
untouched; `git status` lists no modified tracked file from this phase. Nothing was committed.

---

## 3. Security implementation and limitations

### 3.1 URL acceptance (all must hold)

1. Scheme exactly `http` or `https` — `file:`, `data:`, `blob:`, `javascript:`, `mailto:`, `tel:`,
   `ftp:`, `ws:` rejected with reason `scheme`/`malformed`.
2. No embedded credentials (`user:pass@`) — reason `credentials`.
3. Host: IDNA-encoded, lowercased, ≤253 chars, no empty/double-dot/dash-leading labels.
4. Port: the scheme default, an explicitly allowed port, or (only under the local-fixture policy) any
   port; explicitly **denied ports** always refused — reason `port`.
5. URL ≤2048 chars; no whitespace/control characters.
6. **Every** resolved `A`/`AAAA` address must be public. Refused with a named reason: `loopback`,
   `private` (RFC1918, CGNAT `100.64/10`, `192.0.0/24`, `198.18/15`), `link_local`, `multicast`,
   `reserved` (includes `0.0.0.0`, `::`, `::1`), `metadata` (`169.254.169.254`, `fd00:ec2::254` —
   refused even when private addresses are allowed).
7. DNS failure is a refusal (`dns`), never a silent pass.

### 3.2 Enforcement at the browser request layer

| Request kind | Handling |
|---|---|
| top-level document / iframe document | fetched by `DocumentFetcher` from a validated IP, redirects validated per hop, then `route.fulfill`; the browser never resolves or connects |
| redirect chain of a document | followed inside `DocumentFetcher`; a refused hop ends the fetch **before** any connection to it |
| subresource (image, script, stylesheet, XHR/fetch, font, media) | URL validated by the same policy, then proxied with `route.fetch(max_redirects=0)`; a redirect hop is validated before it is followed |
| other navigations (`data:`, `blob:`, `about:`) | `data:`/`blob:` allowed as inline subresources; anything not `http(s)` is aborted for navigations |
| anything that fails validation | `route.abort("blockedbyclient")` and a `BlockedRecord` — never `continue_()` |
| `max_redirects` unsupported by the installed Playwright | redirect-following for subresources is disabled (blocked), and the fallback is recorded in `notes` |

### 3.3 Rebinding and TOCTOU

* **Documents:** fully closed — the connection is made to the address that was validated, so a second
  resolution never happens. TLS still verifies the certificate against the host name (`server_hostname`).
* **Subresources:** `BrowserGuard` re-asks the guard immediately before allowing each request, and
  `UrlGuard` remembers each host's first address set. A later answer that shares no address with it is
  refused as `dns_rebind` and recorded in `result.rebinds`. Legitimate multi-address DNS keeps working
  (overlapping answers are merged). A same-instant flip between our check and Chromium's connect
  remains possible for subresources; closing that requires resolver pinning, which the shared browser
  launcher does not expose. This is stated in code and here rather than papered over.

### 3.4 What is deliberately *not* done

No authentication, cookies injection, CAPTCHA solving, paywall circumvention, headless-detection
evasion or `robots.txt` override. Access-controlled pages are recorded (`access_controlled`,
`robots`, `non_html`) and skipped. `robots.txt` is advisory to us in the sense that *we* obey it
strictly: a `Disallow` removes the URL and a `403`-or-`5xx` robots.txt stops the whole site.

### 3.5 Security limitations (honest list)

1. Subresource connections are still made by Chromium after our check (see 3.3).
2. A site reachable only over a private address cannot be inspected at all; there is no "trusted
   internal host" mode, by design.
3. Certificates are verified with the system trust store; a site with a broken chain is recorded as
   `tls` and not inspected.
4. Response bodies are capped (`max_document_bytes`), so a page whose HTML exceeds the cap is recorded
   as `too_large` rather than silently truncated.
5. `data:`/`blob:` subresources are allowed (they are not network destinations); a page could encode a
   large payload that way, bounded only by the browser.
6. The rebinding detector can be defeated by an attacker who keeps one address constant while
   serving different content from it; that is content spoofing, not SSRF, and is out of scope.

---

## 4. Crawl behaviour and limits

All limits live in `InspectionLimits`, are recorded in the result, and are clamped with a note when a
requested value cannot be honoured (`max_concurrency` > 1 becomes 1, because the synchronous
Playwright API is not thread-safe; `max_pages` ≤ 50, `max_depth` ≤ 4).

| Limit | Default | Enforced by |
|---|---|---|
| `max_pages` | 12 | `Frontier.push` → `page_limit` skip + `limits_hit: ["pages"]` |
| `max_depth` | 2 | `Frontier.push` → `depth` skip |
| `deadline_seconds` | 180 (min 1) | crawl loop + per-page navigation budget → `limits_hit: ["deadline"]` |
| `navigation_timeout_ms` | 20 000 | `DocumentFetcher` socket timeout / `page.goto` |
| `extraction_timeout_ms` | 10 000 | page default timeout for `evaluate` |
| `settle_timeout_ms` | 2 000 | `wait_for_load_state("networkidle")`, failure tolerated |
| `max_document_bytes` | 4 MiB | declared `Content-Length` and actual read → `too_large` |
| `max_redirects` | 5 | `DocumentFetcher` loop → `redirect_loop` |
| `politeness_delay_seconds` | 1.0 (raised to robots `Crawl-delay` if larger) | between page fetches |
| `max_concurrency` | 1 (fixed for Phase 2) | recorded, not faked |

**Identity rules** (`Frontier` + `canonicalize`): fragments dropped (a fragment-only link can never be
a second page — the Phase 1 probe's defect, now a test); trailing slash preserved (`/about` and
`/about/` are distinct and both can be inspected); query strings preserved; file-like targets
(`.pdf`, `.zip`, `.png`, `.css`, `.js`, `.woff2`, …) never crawled; `rel=nofollow` recorded as a skip;
cross-origin links counted and skipped (`cross_origin`); cycles terminate through the seen-set;
self-links deduplicated.

**robots.txt** is fetched through the guarded transport, parsed with RFC 9309 semantics (grouped by
agent, longest matching rule wins, ties go to `Allow`, `*` and `$` supported). Two measured defects are
now tests: group-blind scanning (a hostile `HTTrack`/`puf` group must not close the site) and
first-match-wins (the stdlib parser's behaviour, which would crawl `Disallow: /` + `Allow: /docs/`
wrongly). `Sitemap:` lines are recorded but **not** used to seed the frontier in Phase 2.

---

## 5. Extraction capabilities

One `page.evaluate` call returns the whole page payload; no per-field round trips. Everything named by
the extractor carries a CSS path, which is what makes each claim checkable.

| Area | What is captured (measured in `f22_audit/`) |
|---|---|
| Identity | final URL, requested URL, HTTP status, title, `lang`, meta description, canonical link, charset, viewport meta, viewport size |
| DOM | element count, script count, rendered body-text length, `<main>` presence, empty SPA mount point, `<noscript>` text |
| Landmarks | counts for `header/nav/main/footer/aside/section/article/form`, plus each region's CSS path and link count |
| Headings | level, text, CSS path, in-nav flag (up to 40, flagged as a sample) |
| Sections | the container element and its direct children as bands, with tag, CSS path, aria role, heading, text length, link count, child kinds, has-form/table/image; single-child wrappers are descended (bounded) so a page's real bands appear rather than one giant `<div>` |
| Navigation | `nav`/`header`/`footer` regions with their links (text, href, rel, aria-label, CSS path, visibility) |
| Forms | action (raw + resolved), method, enctype, novalidate, CSS path; controls with tag/type/name/id/label (label element → `aria-label` → `aria-labelledby` → placeholder → title)/required/disabled/readonly/placeholder/autocomplete/pattern/min/max/minlength/maxlength/multiple/checked, `select` options with labels and selection, `textarea` rows/cols, button labels, submit label |
| Tables | caption, column headers, row count, sample row, `thead` presence, links |
| Lists | kind, item count, item shape, sample item, in-nav, links |
| Links | total, internal count, external hosts, samples with rel/aria/in-nav/visibility |
| Assets (references only) | images (current src, srcset, alt, natural dimensions, loading, CSS path), stylesheets, icons with sizes, CSS background-image URLs, `@font-face` families, SVG count. **Nothing is downloaded** |
| Visual | use-counted palette and font stacks from computed styles, font-size and radius distributions, computed-style samples for body/h1–h3/p/a/button/input/header/nav/main/section/footer/table/th/li/card, readable `@media` conditions |
| Interactions | counts for buttons/inputs/selects/textareas/details/aria-expanded/aria-controls/contenteditable/hash anchors/dialog-like, plus ≤20 candidates with an `effect` that is marked **inferred** (0.4) and a note that the control was never activated |
| Responsive | measured width/scroll-width/overflow per viewport (1280×900 and 390×844) plus hidden link and hidden nav counts at phone width |

No control is clicked, no form is submitted, no scrolling or lazy-load forcing is performed.

---

## 6. Evidence model validation

* `fact(value, basis, ...)` **raises** if `basis="observed"` has no evidence, if `basis="inferred"`
  has no confidence, or if confidence is outside 0–1. A dishonest artifact cannot be constructed.
* Evidence kinds are fixed (`page`, `selector`, `screenshot`, `computed-style`, `form`, `link`,
  `header`, `asset`); an unknown kind raises.
* Raw measurements (counts, computed style values, HTTP status, timings) are plain values; obtained
  interpretations (section `role`, `rendering` classification, interaction `effect`) are `inferred`
  facts with confidence and a note. Absent data is `unknown` **and** listed in `page.unavailable`.
* `InspectionResult.evidence_problems()` re-checks the finished artifact and the Markdown report prints
  an "Evidence integrity" section from it.
* Tests: `test_no_evidence_problems` (extraction and crawl), `test_coverage_ratio_is_complete`
  (`evidence_ratio == 1.0`), and `test_every_selector_evidence_resolves_in_the_dom`, which re-renders
  the fixture page in a browser and asserts `document.querySelectorAll(ref).length > 0` for **every**
  `kind="selector"` evidence ref recorded on the page. A fabricated citation therefore fails the
  suite.

Measured coverage on the two real sites: `evidence_ratio 1.0` on both (50/50 and 51/51 observed facts
carry evidence); inferred share 47 % and 59 %, dominated by one inferred section role per section —
honest, and the reason Phase 4's analyst exists.

---

## 7. Automated test results

`venv/Scripts/python.exe -m unittest test_site_inspection -v` → **91 tests, OK, 26 s.**

| Class | Tests | Covers |
|---|---|---|
| `TestCanonicalize` | 14 | schemes, credentials, default/non-default ports, fragment removal, trailing-slash distinction, query retention, dot segments, host case, relative resolution, control characters, length |
| `TestAddressPolicy` | 4 | public addresses, loopback/private/CGNAT/link-local/metadata/reserved/multicast in IPv4 and IPv6, defaults, metadata under permissive policy |
| `TestUrlGuard` | 9 | private IP literal, denial log, host resolving to private, DNS failure, **rebinding detected**, stable multi-address DNS not a rebind, flip to private, denied port, `require()` |
| `TestTransport` | 6 | same-origin redirect chain, **redirect to a denied port refused before connecting** (spies `socket.create_connection` and asserts the trap port was never attempted), redirect loop bound, body-size cap, non-HTML, 404 |
| `TestRobots` | 11 | hostile-agent group ignored, longest-match priority, tie→Allow, `*`/`$`, crawl-delay, specific group over `*`, 403/404/503 policy, multi-agent groups, python.org-shaped file |
| `TestFrontier` | 10 | same-origin, cross-origin, fragment dedupe, query distinctness, trailing slash, binary, unsupported scheme, depth, page budget, nofollow |
| `TestEvidenceModel` | 5 | observed-without-evidence raises, inferred-without-confidence raises, bounded confidence, unknown evidence kind, nested `walk_facts` |
| `TestExtractionLive` | 12 | identity, landmarks/headings, inferred section roles, form labels/select options/textarea/required/submit, table columns and sample row, lists, images/alt/stylesheets, palette/fonts, interaction candidates, no evidence problems, coverage, **evidence refs resolve in the DOM** |
| `TestRunnerLive` | 11 | multi-page discovery, **landing document requested exactly once**, no fragment page, trailing-slash page distinct, robots-disallowed skip, binary/cross-origin skips, nofollow skip, cycle termination, machine-readable reasons, no evidence problems, **trap server never contacted** |
| `TestRunnerSecurityLive` | 4 | redirect-to-internal refused end-to-end with zero trap hits, loopback fixture refused without opt-in, private metadata entry refused, non-HTML landing reported |
| `TestRunnerDegradation` | 4 | deadline stops the crawl with partial results, JS shell recorded as `js_only`, missing metadata recorded as unavailable, `max_pages` enforced |
| `TestReporting` | 1 | Markdown and JSON render for a failed run |

All security and extraction tests run against **local fixture servers**
(`site_inspection_tests/fixtures.py`): a controlled site with 20 routes, hit counters and a robots.txt
whose *rule order* and *group order* are load-bearing, plus a **trap server** on a separate loopback
port whose hit count must stay zero. No test depends on a third-party site.

---

## 8. Real website inspection results

Both runs used conservative limits (`--max-pages 4 --max-depth 1 --timeout 150`), one request per page
with a 1 s delay, and the robots.txt of each site was read through the guarded transport.

### 8.1 `https://www.python.org/` — content/portal site

```
pages: 4 inspected, 0 failed, 102 skipped · blocked requests: 0 · 28.1 s · limits hit: pages
evidence: 102 facts — 50 observed (evidence 1.0), 48 inferred, 4 unknown
robots.txt 200, matched 1 group, allowed (the hostile HTTrack/puf group is present and ignored)
skips: cross_origin 26 · depth 59 · page_limit 17
```

| page | status | time | sections | headings | forms (controls) | tables | images | links |
|---|---|---|---|---|---|---|---|---|
| `/` | 200 | 10.4 s | 5 | 21 (h1×5) | 1 (2) | 1 | 1 | 230 |
| `/psf-landing/` | 200 | 3.5 s | 5 | 11 | 1 (2) | 0 | 1 | 159 |
| `/jobs/` | 200 | 4.2 s | 5 | 28 | 1 (2) | 0 | 19 | 293 |
| `/community/` | 200 | 4.3 s | 5 | 17 | 1 (2) | 0 | 1 | 185 |

Concrete observations: landmarks `header 1 / nav 2 / main 0 / footer 1` on every page (the site has no
`<main>`, recorded as unavailable with the fallback explained); search form `GET /search/` with
`input[type=search][name=q]` labelled "Search This Site" and a "Submit this Search" button; 11 readable
`@media` conditions; palette `rgb(102,102,102)×186`, `rgb(55,118,171)×30`, `rgb(255,211,67)×19`;
fonts `SourceSansProRegular…×501`; no horizontal overflow at 1280 or 390 (93 hidden links at phone
width); five `h1` elements on the home page (a heading-order anomaly worth surfacing).

### 8.2 `https://www.mozilla.org/` — multi-page business site

```
pages: 4 inspected, 0 failed, 130 skipped · blocked requests: 0 · 31.3 s · limits hit: pages
evidence: 128 facts — 51 observed (evidence 1.0), 76 inferred, 1 unknown
skips: cross_origin 84 · depth 24 · page_limit 22
```

| page | status | time | sections | headings | forms (controls) | images | media queries |
|---|---|---|---|---|---|---|---|
| `/` | 200 | 7.8 s | 2 | 26 | 0 | 11 | 13 |
| `/en-US/` | 200 | 4.8 s | 9 | 40 (sampled) | 2 (8) | 22 | 16 |
| `/en-US/products/` | 200 | 3.1 s | 3 | 40 (sampled) | 2 (12) | 29 | 15 |
| `/en-US/privacy/websites/cookie-settings/` | 200 | 9.6 s | 3 | 37 | 2 (6) | 11 | 12 |

Concrete observations: the cookie-settings page's radio groups were extracted with their labels
("I Agree" / "I Do Not Agree"), the language `<select>` with its options, `main 1 / header 1 / aside 1`
landmarks, palette `rgb(0,0,0)×174`, fonts `"Mozilla Text", "Helvetica Neue", Arial, X-LocaleSpecific,
sans-serif ×237`; one lazily-loaded image aborted (`net::ERR_ABORTED`, recorded) and one CSP
report-only console message (recorded).

**What these runs demonstrate:** a URL can be safely inspected, multiple pages are discovered from a
single URL, and the observations are structured, machine-readable and evidence-backed. They do **not**
demonstrate any generation, and no claim of reconstruction is made.

---

## 9. Screenshots and saved artifacts

| Path | Contents |
|---|---|
| [`f22_audit/python.org/inspection.json`](f22_audit/python.org/inspection.json) | 444 KB full observation record |
| [`f22_audit/python.org/inspection.md`](f22_audit/python.org/inspection.md) | human report: pages, sections, forms, palette, skips, blocked, evidence integrity |
| [`f22_audit/python.org/www.python.org-d0.png`](f22_audit/python.org/www.python.org-d0.png) | rendered landing page |
| `f22_audit/python.org/www.python.org-{psf,jobs,community}-d1.png` | rendered depth-1 pages |
| [`f22_audit/mozilla.org/inspection.json`](f22_audit/mozilla.org/inspection.json) | 488 KB full observation record |
| [`f22_audit/mozilla.org/inspection.md`](f22_audit/mozilla.org/inspection.md) | human report |
| [`f22_audit/mozilla.org/www.mozilla.org-d0.png`](f22_audit/mozilla.org/www.mozilla.org-d0.png) | rendered landing page |
| `f22_audit/mozilla.org/www.mozilla.org-en-US*.png` | rendered depth-1 pages (including the cookie-settings page) |
| [`f22_audit/pw_redirect_probe.py`](f22_audit/pw_redirect_probe.py) | the redirect-interception measurement in §0 |

The screenshots are not decoration: they show the pages **with CSS and images applied**, which is the
evidence that fulfilling documents and proxying subresources produces a real render rather than a bare
DOM. If the guard had blocked stylesheets or images, these images would show unstyled text.

The F17–F21 artifacts are untouched.

---

## 10. Known limitations

1. **Nothing consumes these observations yet.** No `WebsiteSpec` file, no Planner projection, no
   generation. That is Phase 3–5 in the Phase 1 roadmap, and Phase 6 (page-shaped frontend) still gates
   faithful reconstruction.
2. **Section roles and rendering classification are inferred** (confidence 0.5–0.7). They are labelled
   as such, never reported as observations, and account for most of the inferred share (47–59 %).
3. **Section granularity is a heuristic**: direct children of `main`/`body` after descending
   single-child wrappers. A page whose content lives three wrappers deep may still yield coarse bands.
4. **No interaction execution**: controls are counted and candidates inferred; nothing is clicked,
   expanded or submitted, so accordions, modals and client-side state transitions are not observed.
5. **JS-only pages are detected, not rendered**: an empty mount point yields a `js_only` gap rather than
   guessed content. There is no scroll/lazy-load forcing.
6. **Assets are references only** — no download, no MIME probing beyond what the DOM exposes, no
   path rewriting. Image `natural` dimensions are 0 for lazy images that had not loaded.
7. **Assertions about layout are thin**: overflow and hidden-link counts at two viewports, computed
   styles for a sample of elements. Breakpoints are reported as readable `@media` conditions, not
   inferred layout thresholds.
8. **Sitemaps are recorded but not crawled**; `Crawl-delay` is honoured; there is no `Retry-After`
   handling beyond the per-page failure record.
9. **Sequential only** (`max_concurrency` fixed at 1) because the synchronous Playwright API is not
   thread-safe. A 4-page inspection takes 28–31 s, most of it page rendering.
10. **Subresource rebinding TOCTOU** remains (see 3.3); documents are fully pinned.
11. **The `env`-dependent bits**: system Edge/Chrome must exist (F19 already requires this); a site with
    an invalid certificate is refused rather than inspected.
12. **Fixture-only opt-in** (`AddressPolicy.allow_loopback/allow_private`, CLI `--allow-local-fixture`)
    exists for the test suite. The CLI exposes it, and a test asserts the fixture is unreachable without
    it; it must never be used for a real site.

---

## 11. Verdict

**READY for the inspection core.**

The phase's completion criteria are met and were demonstrated, not asserted:

* **a URL is safely inspected** — scheme/host/port/address policy on every request, documents fetched
  from validated IPs, redirect hops and subresources validated before contact, rebinding detected, and
  a live test proving an internal server receives **zero** hits when a page redirects to it or embeds an
  image from it;
* **multiple pages are discovered** — 4 pages per site from one URL with 102/130 refusals recorded by
  reason, robots.txt obeyed with RFC 9309 semantics, fragments never becoming pages, cycles
  terminating, and the landing document requested exactly once;
* **useful structured observations with verifiable evidence** — identity, landmarks, sections, headings,
  navigation, forms with per-control labels and validation attributes, tables, lists, links, asset
  references, palette/typography/`@media`, interaction candidates, and two-viewport responsiveness, with
  `evidence_ratio == 1.0`, a test that every selector citation resolves in the DOM, and a suite of 91
  passing tests.

Two conditions come with that verdict, both already in the Phase 1 roadmap: section roles stay
inferred until Phase 4's analyst (with evidence citation) exists, and these observations cannot improve
generation until Phase 5 connects a `WebsiteSpec` to the existing `build_project` funnel.
