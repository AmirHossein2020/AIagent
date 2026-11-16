# F21 — Website Reconstruction: Phase 1 Capability Audit & Architecture Design

**Status:** audit and design only. No source file was modified. No crawler was implemented. No
pipeline was created. Nothing was committed. Existing audit artifacts (F17–F20) are untouched.

**Scope of the evidence in this report.** Every claim below is labelled one of:

| Label | Meaning |
|---|---|
| **VERIFIED** | Executed in this session against the real repository; command and result are in Appendix A. |
| **EXISTS** | Code exists at the cited location and was read; not exercised by an execution in this session. |
| **MISSING** | Searched for and not found. |
| **PROPOSED** | New design. Not implemented. |

Nothing in this report demonstrates URL reconstruction. It does not exist. The one thing that was
demonstrated is that the *primitives* needed for inspection already work on a public external site
(Appendix A.2), and that the existing Planner contract **rejects or corrupts a URL-shaped request**
(Appendix A.3) — which is the central integration fact of Phase 5.

---

## 0. Verdict

**Reusable and already working:** the browser layer (`f19_browser/browser.py`), screenshot capture,
the staged server harness, the deterministic domain/architecture contracts, and the whole
text-to-app generation path. These do not need to be rebuilt.

**Not reusable, must be written:** everything between "a URL" and "a Planner-shaped request". There is
no URL validation, no crawler, no link discovery, no page model, no asset harvesting, no design-token
extraction, no SSRF guard, and no specification format. A grep for `urlparse`, `ipaddress`,
`robots`, `crawl`, `sitemap` across `core/`, `agents/`, `f19_browser/` and `main.py` returns nothing
that inspects a third-party website.

**The gating constraint nobody should discover late:** today's frontend generator cannot render a
multi-page website. `agents/frontend_runtime.py:254 app_source()` is the single canonical shell: one
route (`/`), a tab per domain resource, and no router at all (verified: no `react-router`, no
`Router`, no `window.location` in that file). `wants_crud_scaffold()` returns `True` unconditionally
for `full_stack` (`core/project_contract.py:72`), and `agents/planner.py` only emits page files per
resource. So a reconstructed marketing/documentation site would today become a tabbed CRUD app over
invented resources. Reconstruction fidelity is bounded by the shell, not by the crawler. That is the
first architectural decision Phase 6 has to make, and Section 8 puts it first.

**Recommended Phase 2 milestone:** one URL, ≤12 pages, a validated `WebsiteSpec`, and a *resource
projection* of that spec into the existing `build_project()` — no new frontend shell, no crawler
generality, no asset mirroring. It proves the seam end-to-end without over-promising the visual
result.

---

## 1. Current capability inventory

Legend for "Works": **Yes** = verified by execution; **Read-only** = exists, not executed here;
**No** = missing.

### 1.1 URL input and website inspection — **MISSING**

| | |
|---|---|
| Existing implementation | None for external sites. `main.py:13` accepts a free-text prompt on argv or stdin and passes it straight to `Orchestrator().build_project(prompt)`. |
| Related files | `main.py`, `core/orchestrator.py:276 build_project(project_description: str)` |
| Works | The text path works; there is no URL path. |
| Missing | URL detection, scheme/port/host validation, canonicalisation (fragment, trailing slash, case, default port, `index.html`), redirect-chain recording, robots/sitemap fetch. |
| Reusable | `main.py`'s argv convention (`python main.py "<prompt>"`) is the natural place for a future `--url` flag; `ProjectWorkspace` is the natural place to persist a spec. |

There is no `urlparse` call anywhere in `core/`, `agents/`, or `main.py`. The only URL-shaped strings in
application code are dev-server addresses (`http://127.0.0.1:8000`, `http://127.0.0.1:5173`) written
into *generated* projects.

### 1.2 Browser automation and Playwright — **EXISTS, VERIFIED, fully reusable**

| | |
|---|---|
| Existing implementation | `f19_browser/browser.py:43 browser_context(headless=True, viewport=None, timezone_id=None, artifacts_dir=None)` |
| Engine | Playwright for Python **1.65.2** (VERIFIED). Launches `msedge`, then `chrome`, then bundled Chromium as last resort — **no browser download required** in this environment. |
| Extra behaviour worth keeping | default 1280×900 viewport, default timeout, and a `context.route("**/favicon.ico")` stub so a missing icon is not recorded as an application error. |
| Works | VERIFIED twice: launched a browser and evaluated DOM; navigated to `https://www.python.org/` and got HTTP 200 in 3.52 s. |
| Reusable | **Yes, unchanged.** This is the single most valuable asset for F21. The probe reused it as-is with no modification. |
| Constraint found while reusing it | `BrowserContext` has no `set_viewport_size` in 1.65; responsive measurement must use `page.set_viewport_size(...)`. The probe hit this and used the per-page method. |

### 1.3 Website crawling and internal link discovery — **MISSING**

| | |
|---|---|
| Existing implementation | None. `f19_browser` never leaves localhost: `UISession.goto(path="/")` joins a `base_url` that `ProjectServers` started. `f19_browser/contracts.py:63 discover_projects()` scans **generated output directories**, not websites — the name is easy to misread as crawling; it is not. |
| Works (of what exists) | Local-app navigation is solid. |
| Missing | Frontier/queue, depth accounting, canonical URL dedupe, same-origin filter, `robots.txt` (group-aware), `sitemap.xml`, politeness delay, page budget, termination reasons. |
| Reusable | Nothing directly. The probe's 2-page BFS (~25 lines) shows the shape, and exposed two real hazards (1.3.1, 1.3.2). |

**1.3.1 `robots.txt` must be parsed group-aware.** The probe's first version scanned every `Disallow:`
line and concluded `https://www.python.org/` was forbidden. It is not: `/` is disallowed for the
`HTTrack`, `puf`, `MSIECrawler` and `Nutch` user-agent groups, not for `*`. Using
`urllib.robotparser.RobotFileParser` (stdlib, group-aware) resolved it — VERIFIED: `can_fetch_root:
true`, `/webstats/` and `/~guido/orlijn/` false, `Crawl-delay` absent. Hand-rolling this inside a crawl
loop is a defect waiting to happen.

**1.3.2 243 vs 247 links on the same document.** The probe fed `nav` links back into the frontier and
re-visited `https://www.python.org/#content` as if it were a second page (status `0`, 0.03 s, 147
internal links instead of 134). A fragment is the same document. Canonicalisation is a required,
explicit stage — not a detail of the queue.

### 1.4 DOM and rendered-page extraction — **PARTIAL**

| | |
|---|---|
| Existing implementation | `f19_browser/browser.py:79 UISession` with `heading()`, `section(resource)`, `tabs()`, `control()`, `control_shape()`, `items()`, `item_texts()`, `form_error()`, `alert()`, `overflow()`. |
| What it actually is | An **assertion layer bound to an F18 field contract** for *our own* generated app. `section(resource)` looks for the shell's `data-resource` sections; `control(field, prefix)` looks for the shell's control naming convention; `items(resource)` counts the shell's list items. |
| Works | Read-only. It is exercised heavily by F19 and is the reason F19 can prove UI behaviour. |
| Missing | A generic page→structure extractor: no dependency on our own DOM conventions, outputs landmarks, headings, sections, forms, collections, and link graph for an arbitrary page. |
| Reusable | The *idea* of one `page.evaluate()` returning a plain dict — and the browser context. Not the selectors. |
| Evidence it is buildable | VERIFIED: the probe's single `PAGE_FACTS` JS expression returned title, lang, meta description, landmark counts (`header:1, nav:2, main:0, footer:1, section:1`), 24 headings, 2 forms with control/`required`/label detail, 1 table, `ul/ol/li` counts, image sources with natural sizes, stylesheet hrefs, top-15 element counts, a 10-entry colour palette and a 6-entry font list — for a page it had never seen. |

Note the `main: 0` result: a very common, real-world structure has no `<main>`. Landmark presence
cannot be assumed; the extractor must degrade (body → inferred content region) and record the fact.

### 1.5 Screenshots and visual analysis — **EXISTS (capture), MISSING (analysis)**

| | |
|---|---|
| Existing implementation | `f19_browser/browser.py:145 screenshot(name)` writes into a per-case artifacts directory. |
| Works | VERIFIED: the probe wrote two PNGs to `f21_audit/probe/shots/`. |
| Missing | Any *analysis* of pixels. No colour sampling from images, no layout-region detection, no visual diff. Colour/typography today come from **computed styles in the DOM**, which is strictly better than reading pixels for tokens — and is what the probe used. |
| Reusable | Capture: yes, as-is. Analysis: not needed for MVP; keep screenshots as human evidence and as an `Evidence` reference in the spec. |

### 1.6 Asset discovery and downloading — **MISSING**

| | |
|---|---|
| Existing implementation | None. No `urlretrieve`, no download path, no asset directory in generated projects. `f19_browser/api.py` and `core/smoke.py` call `urllib.request.urlopen` only against localhost APIs. |
| Works | Nothing for external assets. |
| Missing | Discovery (`img[src]`, `img[srcset]`, `link[rel=icon]`, `<source>`, `@font-face` via CSSOM, `background-image` via computed style), MIME/size inspection, safe download, rewriting into the generated project, licence/attribution capture. |
| Reusable | The probe already records `img.src`, alt text and natural dimensions, and stylesheet hrefs — enough to *discover* refs. |
| Recommendation | MVP: discover and *reference* (absolute URLs + recorded dimensions/alt), do not mirror. Mirroring adds storage, bandwidth, licence and path-rewriting problems before the seam is even proven. |

### 1.7 CSS, layout, typography and responsive analysis — **PARTIAL (measurement only), tokens MISSING**

| | |
|---|---|
| Works | VERIFIED measurement: computed `font-family/font-size/font-weight/color/background/width/height/border-radius/display` per sampled element; a use-counted palette (`rgb(102, 102, 102)` ×91, `rgb(55, 118, 171)` ×23, `rgb(255, 211, 67)` ×19 …); font stacks by use count (`SourceSansProRegular, Arial, sans-serif` ×231); stylesheet list; horizontal-overflow check at 1280 and 390 (both `scroll == client`, i.e. no overflow). |
| Missing — the important part | **The generated frontend has no design-token layer at all.** `grep` for `--color`, `--space`, `--radius`, `--font` custom properties across `agents/` returns nothing. Styling is literal CSS inside `agents/domain_generator.py:1245 _css_source()` and a `css` string in `agents/template_generator.py:601`. |
| Consequence | "Design tokens" are a **PROPOSED** artifact, not an existing one. Reconstruction cannot hand tokens to anything today; a `src/tokens.css` (or `:root` block) must be introduced and consumed by the shell, and `agents/validator.py:240 check_app_shell` must learn about it. |
| Also missing | Spacing scale derivation, breakpoint inference (the probe measured one phone width, not a sweep), colour *roles* (surface/text/accent vs raw values), dark-mode detection (`prefers-color-scheme`). |

### 1.8 Form and interaction discovery — **PARTIAL / incidental**

| | |
|---|---|
| Works | VERIFIED: the probe extracted per-form `action`, `method`, and per-control `tag/type/name/label/required` — e.g. `action=/search/`, `GET`, `input[type=search][name=q]` labelled "Search This Site". Interaction *census*: buttons 1, inputs 1, `details/summary` 0, `aria-expanded` 0, hash anchors 8. |
| What exists in F19 | Contract-bound *exercise* of known interactions (`fill`, `select_option`, `submit_create`, `open_edit`, `save_edit`, `delete_item`, `activate`). It proves our app works; it does not *discover* what an unknown site does. |
| Missing | A state-transition model: click targets worth trying, resulting DOM deltas, modal/tab/accordion/dropdown recognition, search/filter/sort/pagination detection, and a bounded "safe click" policy (never submit destructive or external actions). |
| Reusable | Census counters and the `preventDefault`-safe in-page evaluation pattern. The interaction model itself is new. |

### 1.9 Multi-page website representation — **MISSING**

| | |
|---|---|
| Existing implementation | None. There is no page/route model anywhere. |
| Closest thing | `ProjectWorkspace` (a directory of files), and `core/domain.py DomainContract` (resources, not pages). |
| Missing | Site graph (nodes = canonical URLs, edges = nav/body links), information architecture (primary nav, footer nav, breadcrumb), per-page section model, shared-component detection across pages. |
| Reusable | `ResourceSpec`/`FieldSpec` validation patterns and the error style in `core/domain.py` are a good template for a `PageSpec` validator. |

### 1.10 Structured specifications → Planner input — **MISSING, and actively hostile to URLs**

| | |
|---|---|
| Existing implementation | A **string** is the only input. `Orchestrator.build_project(project_description)` → `ManagerAgent.plan_project(project_description)` (`agents/manager.py:16`) → `validate_plan(plan, user_request)` (`core/project_contract.py:109`). |
| Why a URL breaks it | VERIFIED. See Appendix A.3: for `"https://www.python.org/"`, `classify_project_type → full_stack`, **`infer_resource → "http"`**, **`requested_entities → ["http"]`**, `wants_crud_scaffold → True`. The Planner would be told to model a domain whose primary entity is `http`. |
| Second, subtler break | `validate_plan` calls `uncovered_request_entities(request, resources)` (`core/project_contract.py:207`), a **lexical plural-noun check**. Prose describing the same site ("…pages, navigation, a site search form, events, success stories and downloads") produced `uncovered → ['reproduce','page','event','story','download']` against a one-resource plan — every planner attempt would be rejected until the LLM happened to declare `page`, `event`, `story`, `download` as resources. |
| Consequence for design | The spec→request projection is not "write a paraphrase". It is a **constrained projection**: prose must lead with the primary entity (so `infer_resource` is sane) and must avoid plural nouns that the spec's own entity model does not declare (so `uncovered_request_entities` stays empty). This is a testable property, and Section 7 makes it a unit test. |
| Reusable | `validate_plan`, `contract_from_plan`, `bind_architecture`, `validate_architecture` — unchanged. They are the guardrail the projection must satisfy. |

### 1.11 URL security and SSRF protection — **MISSING**

| | |
|---|---|
| Existing implementation | **None.** `grep -rn "ipaddress\|is_private\|is_loopback"` across the repository (excluding `venv/`, generated outputs) returns zero hits in application code. |
| The only private-address strings | `ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]` in *generated* Django settings, and `VITE_API_PROXY_TARGET` defaults — both about serving our own app, not about validating a user-supplied URL. |
| Missing | Scheme allowlist, DNS resolution + private/link-local/loopback/metadata-IP rejection, redirect re-validation, per-subresource validation, port policy, response-size caps, `Content-Type` allowlisting for downloads, and a kill switch. |
| Reusable | `agents/validator.py`'s failure-reporting style (`_fail(scope, message)`) is the right shape for a `UrlRejected(reason, rule)` error. Nothing else. |

### 1.12 Existing integration points in the orchestrator — **EXISTS**

Single entry, single funnel — good news for integration:

```
main.py:13
  └─ Orchestrator.build_project(project_description: str)   core/orchestrator.py:276
       ├─ ManagerAgent.plan_project(str)                    agents/manager.py:16      [LLM]
       ├─ validate_plan(plan, request)                      core/project_contract.py:109
       ├─ ArchitectureAgent.design(plan)                    agents/architecture.py:28 [LLM]
       ├─ validate_architecture(...)                        core/project_contract.py:240
       ├─ contract_from_plan(plan) + bind_architecture(...)  core/domain.py:372, :404
       ├─ ProjectWorkspace(plan["project_name"])            core/project_workspace.py
       ├─ PlannerAgent.create_blueprint(plan) → tasks       agents/planner.py:24
       ├─ TemplateGenerator.generate_react / domain_template.generate_frontend
       ├─ _repair_stage(...) → validator.validate(...)      agents/validator.py:372  [loop]
       ├─ per-task generators (backend/frontend)            agents/backend_generator.py, frontend_generator.py
       ├─ SmokeTester.run(root, plan)                       core/smoke.py:1090
       └─ repair + final validation
```

Facts that matter for Phase 5:

* `build_project` returns `bool` and prints stage failures; there is **no** object that carries a spec.
* The contract (`self._contract`, `core/domain.py DomainContract`) is the single source of truth after
  `bind_architecture` — the blueprint, the scaffold, validation and smoke all consume it. A spec must
  therefore *become* a plan/contract, not sit beside it.
* `PlannerAgent.create_blueprint` derives **every frontend file from `contract.resources`**:
  `{Form,List,Item}.jsx`, `{X}Page.jsx`, and `appConfig.js` (copy only). There is no path by which a
  non-CRUD static page enters the blueprint. (PROPOSED change; see Section 8, Phase 6.)

---

## 2. Exact reusable components

| Component | Location | Reuse in F21 | Change needed |
|---|---|---|---|
| `browser_context(headless, viewport, timezone_id, artifacts_dir)` | `f19_browser/browser.py:43` | Inspection browser | None |
| Screenshot capture | `f19_browser/browser.py:145` | Evidence per page | None |
| `ProjectServers` (real Django + Vite for a staged project) | `f19_browser/servers.py:60` | Final verification of the reconstructed app | None |
| `stage_project` / `ensure_frontend_dependencies` / `release_staged` | `f19_browser/staging.py` | Verify without polluting `output/`; dedupe `node_modules` by manifest hash | None |
| `Api` (localhost HTTP, fixtures + cross-check) | `f19_browser/api.py:17` | Post-generation data checks | None |
| `CaseResult` / `DomainResult` | `f19_browser/results.py:11,31` | Report shape for spec-validation results | None |
| `SmokeTester.run(root, plan)` | `core/smoke.py:1090` | Existing runtime verification stage | None |
| `ProjectValidatorAgent.validate(...)` | `agents/validator.py:372` | Existing static validation + repair loop | `tokens.css` awareness later (Section 8) |
| `Orchestrator.build_project(str)` | `core/orchestrator.py:276` | The convergence target | None (called, not edited) |
| `validate_plan` / `validate_architecture` / `validate_resources` | `core/project_contract.py:109,240`, `core/domain.py:289` | Guardrails the projection must pass | None |
| `AIClient` + `AIRouter` (Groq primary, Gemini fallback) | `core/ai_client.py:4`, `core/providers/router.py` | Site *analysis* (purpose, component naming, entity inference) | New `"site_analyst"` route entry (PROPOSED) |
| `ProjectWorkspace.write_file` | `core/project_workspace.py` | Persist `website_spec.json` next to the project | None |
| `f21_audit/probe_capability.py` | this repo | Evidence and seed for the extractor's JS | Throwaway; not imported by anything |

**Do not reuse:** `UISession`'s selectors and assertions (bound to our own shell's DOM contract), and
`discover_projects()` (finds generated projects, not pages).

---

## 3. Missing capabilities (the whole F21 delta)

1. `UrlGuard` — canonicalisation + SSRF policy (Section 6).
2. `Politeness` — `robots.txt` (group-aware), `sitemap.xml`, crawl-delay, UA string.
3. `Frontier` — BFS with depth/page budgets, canonical dedupe, termination reasons.
4. `PageExtractor` — one in-page JS payload returning generic page structure (landmarks, headings,
   sections, forms, collections, links, media, styles) with no knowledge of our shell.
5. `DesignExtractor` — palette→roles, type scale, spacing sample, radii, breakpoints, dark mode.
6. `AssetIndex` — discovery, MIME/size probe, reference (MVP) or mirror (later).
7. `InteractionProbe` — bounded, safe census of state transitions.
8. `SiteAnalyst` — LLM-assisted *interpretation* on top of measured facts: purpose, IA naming,
   component taxonomy, entity/field inference. Must never invent evidence.
9. `WebsiteSpec` schema + `SpecValidator` (Section 5).
10. `SpecProjector` — spec → constrained request prose + entity list, plus the identity/design sidecar
    the generators will eventually consume (Section 7).
11. `UrlGuard` tests, including the private-address corpus and redirect-to-metadata-IP cases.

---

## 4. Proposed architecture

### 4.1 Pipeline and the contract on every edge

```
 A  User Website URL (string, argv/API)
 │  ── contract: {"url": str, "authorized": true, "mode": "reconstruct"}
 ▼
 B  UrlGuard.validate  ─────────────► Rejected(reason, rule)        [no network beyond DNS]
 │  ── contract: TargetUrl {canonical_url, host, origin, scheme, resolved_ips[], port}
 ▼
 C  Politeness.load  ──────────────► RobotsPolicy {rules, crawl_delay, sitemap_urls[]}
 │  ── contract: RobotsPolicy + FetchBudget {max_pages, max_depth, deadline, max_bytes}
 ▼
 D  BrowserSession.open(TargetUrl) ─► InspectionSession {context, page, guard, budget}
 ▼
 E  PageInspector.capture(url) ────► PageFacts (raw measurements, no interpretation)
 │      · status, final_url, redirect_chain[], timing, bytes
 │      · title, lang, meta, landmarks, heading outline
 │      · sections[], forms[], collections(tables/lists), media[], stylesheets[]
 │      · links[] (href, text, rel, internal/external), hash-anchors
 │      · computed styles + palette + fonts, viewports[{w,h,overflow}]
 │      · screenshot path, console/network errors
 ▼
 F  Frontier (bounded BFS) ────────► crawl log: visited[], skipped[{url,reason}], depth map
 │      contract: CrawlResult {pages: [PageFacts], skipped: [SkipReason], limits_hit: [str]}
 ▼
 G  DesignExtractor.analyze ───────► DesignFacts {palette_roles, type_scale, spacing, radii,
 │                                              breakpoints, dark_mode, evidence[]}
 ▼
 H  AssetIndex.build ──────────────► Assets {images[], icons[], fonts[], stylesheets[]}
 │      each: {url, kind, alt, dimensions, mime, bytes?, referenced_by[]}
 ▼
 I  InteractionProbe.run ──────────► Interactions {forms[], state_transitions[], controls[]}
 │      contract: every transition record has before/after DOM digest + safety class
 ▼
 J  SiteAnalyst.interpret ─────────► SemanticLayer {purpose, ia, component_taxonomy,
 │                                              entities[], field_inferences[], gaps[]}
 │      LLM allowed here only; every output item must cite PageFacts evidence ids
 ▼
 K  SpecAssembler.merge ───────────► WebsiteSpec v1.0 (Section 5)  ← single artifact
 ▼
 L  SpecValidator.validate ────────► Valid(WebsiteSpec) | SpecRejected(errors[], warnings[])
 ▼
 M  SpecProjector.project ─────────► ProjectionRequest {description: str, entities[], hints{}}
 │      invariants: lead noun == primary entity; no plural noun outside declared entities;
 │                  classify_project_type(description) == desired; project_name valid
 ▼
 N  Orchestrator.build_project(description)      ← UNCHANGED existing pipeline
 ▼
 O  Independent application in output/<name>/   ← existing generators
 ▼
 P  Validator + SmokeTester + f19_browser       ← UNCHANGED existing verification
```

### 4.2 Stage contracts (normative shapes)

All stages are **pure functions over JSON-serialisable objects**, except D/E/I which own the browser.
Every stage returns either its payload or `StageFailure {stage, reason, retryable, partial}`.
A failure at F–J degrades to a **partial spec** with `gaps[]` entries; it never silently continues with
invented data.

| Edge | Producer → Consumer | Payload | Rules |
|---|---|---|---|
| A→B | caller → guard | `{"url": str, "authorized": bool}` | `authorized` must be explicit for non-public hosts |
| B→C | guard → politeness | `TargetUrl{canonical_url, origin, host, port, scheme, resolved_ips}` | only `http`/`https`; port in {80,443} unless explicitly allowed |
| C→E | politeness → inspector | `RobotsPolicy{crawl_delay, disallow[], allow[], sitemap_urls[]}` + `FetchBudget` | `robots` denial removes URL from frontier, records `SkipReason("robots")` |
| E→F | inspector → frontier | `PageFacts` (Section 5.2) | every field is a measurement; no guesses |
| F→G,H,I | crawl → analyzers | `CrawlResult` | analyzers may only read `pages`; they may re-open the browser read-only |
| G,H,I→J | analyzers → analyst | `DesignFacts`, `Assets`, `Interactions` | analyst sees facts, not the live web |
| J→K | analyst → assembler | `SemanticLayer` | every claim carries `basis` + `evidence[]` |
| K→L | assembler → validator | `WebsiteSpec` | schema + semantic rules (Section 5.5) |
| L→M | validator → projector | `Valid(WebsiteSpec)` | projection only from a valid spec |
| M→N | projector → orchestrator | `ProjectionRequest` | must satisfy `validate_plan` preconditions (Section 7.2) |

### 4.3 Why this is not a second pipeline

Stages B–M produce **one artifact** (`WebsiteSpec`) and **one string + sidecar** (`ProjectionRequest`).
Everything from N onward is the existing pipeline, byte-for-byte. Nothing in `agents/` or `core/` is
forked, wrapped or duplicated. `build_project` is called, not reimplemented, and the text-to-app path
keeps calling it with the user's own prose.

---

## 5. Website Specification schema (PROPOSED, v1.0)

### 5.1 Envelope and provenance

The schema's whole point is that **observed facts and inferred behaviour are different fields, not
different prose**. One wrapper carries that distinction:

```json
"Fact": {
  "type": "object",
  "required": ["value", "basis"],
  "properties": {
    "value": {},
    "basis": {"enum": ["observed", "inferred", "unknown"]},
    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    "evidence": {"type": "array", "items": {"$ref": "#/$defs/Evidence"}},
    "note": {"type": "string", "maxLength": 240}
  },
  "if": {"properties": {"basis": {"const": "observed"}}},
  "then": {"required": ["evidence"], "properties": {"evidence": {"minItems": 1}}}
}
```

```json
"Evidence": {
  "type": "object",
  "required": ["kind", "ref"],
  "properties": {
    "kind": {"enum": ["page", "selector", "screenshot", "computed-style", "form", "link", "header", "asset"]},
    "ref": {"type": "string"},
    "page": {"type": "string"},
    "excerpt": {"type": "string", "maxLength": 200}
  }
}
```

Rule enforced by the validator: `basis: "observed"` without `evidence` is a hard error. `basis:
"inferred"` must carry `confidence`. `basis: "unknown"` is legal only inside `gaps`.

Raw measurements (counts, computed style values, HTTP status, timings) are **plain values** — they are
observed by construction and do not need wrapping. The wrapper exists for *semantic* fields.

### 5.2 `PageFacts` (measured; never interpretive)

```json
{
  "url": "https://www.python.org/",
  "final_url": "https://www.python.org/",
  "status": 200,
  "redirect_chain": [],
  "depth": 0,
  "seconds": 3.52,
  "bytes_html": 41233,
  "title": "Welcome to Python.org",
  "lang": "en",
  "meta_description": "The official home of the Python Programming Language",
  "landmarks": {"header": 1, "nav": 2, "main": 0, "footer": 1, "section": 1, "aside": 0},
  "headings": [{"level": 1, "text": "Functions Defined"}, {"level": 2, "text": "Get Started"}],
  "sections": [
    {"index": 0, "role_guess": "hero", "selector": "header", "heading": null,
     "child_kinds": ["nav", "form"], "text_length": 812}
  ],
  "forms": [
    {"selector": "form[action='/search/']", "action": "/search/", "method": "GET",
     "controls": [{"tag": "input", "type": "search", "name": "q",
                   "label": "Search This Site", "required": false}],
     "submit_label": null}
  ],
  "collections": [
    {"kind": "table", "selector": "table", "rows": 1, "columns": [], "sortable": false},
    {"kind": "list", "selector": "ul.jobs", "items": 4, "item_shape": ["a", "time"]}
  ],
  "media": [{"kind": "img", "src": "https://www.python.org/static/img/python-logo.png",
             "alt": "python™", "natural": [580, 164]}],
  "stylesheets": ["https://www.python.org/static/stylesheets/style.6cb9f297dd80.css"],
  "styles": {
    "palette": [{"value": "rgb(102, 102, 102)", "uses": 91}],
    "typography": [{"family": "SourceSansProRegular, Arial, sans-serif", "uses": 231}],
    "samples": {
      "h1": {"font_size": "21px", "font_weight": "400", "color": "rgb(255, 211, 67)"},
      "button": {"font_size": "16px", "background": "rgb(43, 91, 132)", "radius": "6px"}
    }
  },
  "links": {"total": 215, "internal": 134, "external_hosts": ["docs.python.org", "pypi.org"]},
  "links_out": [{"href": "/docs/", "text": "Docs", "rel": "", "in_nav": true}],
  "interactive": {"buttons": 1, "inputs": 1, "details": 0, "aria_expanded": 0, "hash_anchors": 8},
  "responsive": [{"viewport": [1280, 900], "overflow": false},
                 {"viewport": [390, 844], "overflow": false, "hidden_elements": 12}],
  "screenshot": "f21_audit/probe/shots/page1.png",
  "errors": {"console": [], "network": []}
}
```

### 5.3 `WebsiteSpec`

```json
{
  "spec_version": "1.0",
  "reconstruction_id": "uuid",
  "source": {
    "url": "https://www.python.org/",
    "final_url": "https://www.python.org/",
    "fetched_at": "2026-11-15T12:00:00Z",
    "user_agent": "AIDeveloper-Reconstruction/0.1 (+...; obeys robots.txt)",
    "http_status": 200,
    "authorized_by": "user"
  },
  "limits": {"max_pages": 12, "max_depth": 2, "deadline_seconds": 180,
             "pages_visited": 2, "limits_hit": []},
  "identity": {
    "title": {"value": "Python.org", "basis": "observed",
              "evidence": [{"kind": "page", "ref": "/", "page": "/"}]},
    "purpose": {"value": "Landing site for the Python programming language, pointing to docs, downloads and community resources",
                "basis": "inferred", "confidence": 0.82,
                "evidence": [{"kind": "page", "ref": "/", "page": "/"}]},
    "audience": {"value": "Developers", "basis": "inferred", "confidence": 0.6, "evidence": []},
    "language": {"value": "en", "basis": "observed", "evidence": [{"kind": "page", "ref": "/"}]}
  },
  "information_architecture": {
    "primary_nav": [{"label": "Docs", "target": "/docs/", "basis": "observed",
                     "evidence": [{"kind": "link", "ref": "/docs/", "page": "/"}]}],
    "footer_nav": [], "breadcrumbs": [],
    "route_tree": {"path": "/", "children": [{"path": "/docs/"}, {"path": "/downloads/"}]}
  },
  "pages": [
    {
      "route": "/",
      "url": "https://www.python.org/",
      "status": 200,
      "title": {"value": "Welcome to Python.org", "basis": "observed",
                "evidence": [{"kind": "page", "ref": "/"}]},
      "layout": {"value": "header-nav + hero + 4-card feature grid + footer",
                 "basis": "inferred", "confidence": 0.7,
                 "evidence": [{"kind": "screenshot", "ref": "shots/page1.png"}]},
      "sections": [
        {"role": "header", "order": 0, "observed": true},
        {"role": "hero", "order": 1, "observed": true, "heading_level": 1},
        {"role": "feature_grid", "order": 2, "observed": true, "items": 4},
        {"role": "footer", "order": 3, "observed": true}
      ],
      "components": ["site-header", "primary-nav", "search-form", "feature-card", "site-footer"],
      "collections": [],
      "forms": ["site-search"],
      "interactions": [],
      "responsive_notes": {"value": "no horizontal overflow at 390 or 1280",
                           "basis": "observed", "evidence": [{"kind": "computed-style", "ref": "viewport"}]},
      "screenshot": "shots/page1.png"
    }
  ],
  "components": [
    {
      "id": "site-header",
      "kind": "header",
      "appears_on": ["/", "/docs/"],
      "anatomy": {"children": ["logo", "primary-nav", "search-toggle"]},
      "variants": {"mobile": "collapsed nav behind a Close button"},
      "styles": {"background": "rgb(43, 91, 132)", "height": "auto"},
      "observed": true,
      "evidence": [{"kind": "selector", "ref": "header", "page": "/"}]
    },
    {
      "id": "feature-card",
      "kind": "card",
      "appears_on": ["/"],
      "anatomy": {"children": ["h2", "p", "cta-link"]},
      "observed": true,
      "evidence": [{"kind": "selector", "ref": "section .card", "page": "/"}]
    }
  ],
  "design": {
    "palette_roles": {
      "surface": {"value": "#ffffff", "basis": "inferred", "confidence": 0.5, "evidence": []},
      "text_primary": {"value": "rgb(102, 102, 102)", "basis": "observed",
                       "evidence": [{"kind": "computed-style", "ref": "body", "page": "/"}]},
      "accent": {"value": "rgb(55, 118, 171)", "basis": "observed",
                 "evidence": [{"kind": "computed-style", "ref": "a", "page": "/"}]}
    },
    "palette_raw": [{"value": "rgb(102, 102, 102)", "uses": 91}],
    "type_scale": [{"role": "h1", "size": "21px", "weight": "400"},
                   {"role": "body", "size": "16px", "weight": "400"}],
    "font_stacks": [{"role": "body", "value": "SourceSansProRegular, Arial, sans-serif", "uses": 231}],
    "spacing": {"value": "8px grid (inferred from computed margins)", "basis": "inferred", "confidence": 0.4, "evidence": []},
    "radii": [{"value": "6px", "where": "button"}],
    "breakpoints": [{"value": "unknown", "basis": "unknown"}],
    "dark_mode": {"value": "not detected", "basis": "observed", "evidence": [{"kind": "computed-style", "ref": "prefers-color-scheme"}]}
  },
  "assets": {
    "images": [{"url": "https://www.python.org/static/img/python-logo.png", "kind": "logo",
                "alt": "python™", "dimensions": [580, 164], "mirrored": false, "observed": true}],
    "icons": [], "fonts": [], "stylesheets": ["https://www.python.org/static/stylesheets/style.6cb9f297dd80.css"]
  },
  "entities": [
    {
      "name": "event",
      "evidence_surfaces": ["/events/ list", "event detail pages"],
      "crud_evidence": {"list": true, "create": false, "edit": false, "delete": false},
      "basis": "inferred",
      "confidence": 0.6,
      "fields": [
        {"name": "title", "type": "str", "required": true, "basis": "observed",
         "evidence": [{"kind": "selector", "ref": "ul.events a", "page": "/"}]},
        {"name": "starts_at", "type": "datetime", "required": false, "basis": "inferred", "confidence": 0.5, "evidence": []}
      ]
    }
  ],
  "gaps": [
    {"scope": "/webstats/", "reason": "robots", "detail": "Disallow for * in robots.txt", "impact": "page omitted"},
    {"scope": "breakpoints", "reason": "not_measured", "detail": "only 1280 and 390 viewports sampled"},
    {"scope": "authentication", "reason": "access_controlled", "detail": "login form present; not exercised"}
  ],
  "provenance_summary": {"observed_fields": 41, "inferred_fields": 9, "unknown_fields": 2}
}
```

### 5.4 Entity model — the bridge to the Planner

`entities[]` is the only part of the spec that the existing pipeline consumes today. It is derived from
**observable data surfaces**: a table header row, a repeating card with a fixed field set, a form's
controls, a detail route. Each field records which surface produced it. Nothing is invented: if a site
has no data surface, `entities` is empty and the projection must choose `frontend_only` (see 7.3).

`crud_evidence` is deliberately separate from `fields`: "this site lists events" and "this site lets
you create events" are different observations, and only the second justifies a create form.

### 5.5 Spec validation rules

Hard errors (spec rejected, no generation):
1. Schema conformance; `spec_version` supported; `source.url` present.
2. `identity.title` is `observed` with evidence, or the spec is rejected (we do not guess names).
3. `pages` non-empty; every `page.url` is a canonical URL under `source.final_url`'s origin.
4. Every `observed` claim has ≥1 `Evidence` whose `page` exists in `pages` (or is the spec-level page).
5. `entities[].name` is snake_case and unique; every `related_to` names a declared entity; no `fk` cycle
   — reuse `core/domain.py:_reject_cycles` semantics rather than reimplementing.
6. Every `entity.fields` entry passes `core.domain._validate_field` rules (type, max_length, choices); an
   inferred field that fails is dropped and logged as a gap, not silently coerced.
7. `provenance_summary.inferred_fields` ≤ 40 % of all semantic fields, else the spec is "too speculative"
   and rejected with a warning the user must acknowledge.
8. No asset URL outside `same-origin ∪ recorded-asset-hosts`.

Soft warnings (generation proceeds, reported to the user): missing `main` landmark, heading-level skips
(the observed python.org page had **five `h1` elements** — a real anomaly worth surfacing), missing alt text,
no `<title>`, `lang` absent, palette with >24 distinct colours, single-viewport responsive evidence.

---

## 6. Scope and security design

### 6.1 Limits (MVP defaults, all configurable, all enforced in code not prose)

| Limit | Default | Hard ceiling | On hit |
|---|---|---|---|
| `max_pages` | 12 | 50 | stop crawl, record `limits_hit: ["pages"]` |
| `max_depth` | 2 | 4 | do not enqueue deeper links |
| `per_page_timeout` | 20 s | 45 s | skip page, `SkipReason("timeout")` |
| `crawl_deadline` | 180 s | 600 s | stop, keep partial spec |
| `per_response_bytes` | 8 MB | 25 MB | abort page body, `SkipReason("too_large")` |
| `total_bytes` | 40 MB | 200 MB | stop crawl |
| `max_assets` | 40 | 200 | record remaining as references only |
| `max_asset_bytes` | 5 MB | 20 MB | reference, do not mirror |
| `concurrency` | 1 | 2 | — |
| `politeness_delay` | 1.0 s | max(1.0, robots `Crawl-delay`) | sleep between page fetches |
| `max_redirects` | 5 | 8 | `SkipReason("redirect_loop")` |
| `max_spec_bytes` | 8 MB | 32 MB | truncate `links_out`, keep sections |

### 6.2 URL acceptance (`UrlGuard`)

Accept only if **all** hold:
1. Scheme is exactly `http` or `https` (reject `file:`, `data:`, `blob:`, `javascript:`, `ftp:`, `ws:`).
2. Host is a DNS name or public IP literal; length ≤ 253; no userinfo (`user:pass@`); no IDN
   homograph-only host (record the punycode form).
3. Port is 80/443, or explicitly listed in `--allow-port`.
4. Every `A`/`AAAA` record resolves to a **public** address. Reject `is_private`, `is_loopback`,
   `is_link_local`, `is_multicast`, `is_reserved`, `is_unspecified`, `100.64.0.0/10` (CGNAT), and the
   cloud metadata addresses `169.254.169.254` and `fd00:ec2::254`.
5. If the host is an IP literal, apply rule 4 to it directly.
6. **Re-validate on every redirect hop and every subresource**, because the browser follows redirects
   itself and will cheerfully fetch `http://127.0.0.1:8000/admin` if a page links to it.

### 6.3 Implementation note that matters

Playwright cannot pin a destination IP per request, so rules 4 and 6 are enforced by **request
interception**: install `context.route("**/*", ...)` before the first `goto`, and for each request —
document, XHR, image, font, stylesheet — resolve the host (cached per host for the session) and
`route.abort()` anything that fails policy, recording a `SkipReason`. Also abort navigations whose
scheme is not in the allowlist (a `blob:`/`data:` navigation is a common escape hatch) and any request
to a host that is not `same-origin ∪ allowlisted-asset-host`. This is the single most important
non-obvious design point in F21: **validation at the URL boundary alone is not SSRF protection** when a
browser is doing the fetching.

### 6.4 Same-origin and cross-origin rules

* **Crawl**: strictly the same origin as `source.final_url` (scheme + host + port). Subdomains are
  *not* crawled by default; `--include-subdomains` accepts them as an explicit widening and records it
  in `limits`.
* **Assets**: discovered from any origin; **fetched** only from the same origin or an explicitly
  allowlisted CDN host. Everything else becomes a reference with `mirrored: false`.
* **Outbound links**: recorded with counts by host (the probe found ≥10 external hosts on python.org),
  never followed.
* **Redirects**: follow up to the cap, but only within the same origin; a cross-origin redirect is
  recorded and the chain is abandoned (`SkipReason("cross_origin_redirect")`). https→http downgrade is
  rejected.

### 6.5 Robots, politeness, and honesty

* `robots.txt` parsed with `urllib.robotparser` against our **exact** UA string, falling back to `*`.
  A `Disallow` removes the URL from the frontier and is recorded as a gap. `Crawl-delay` is honoured.
* `sitemap.xml` (and `Sitemap:` lines in robots) is read for *discovery hints only*; sitemap URLs enter
  the frontier at depth 0 but still pass the page budget.
* UA is descriptive and stable: `AIDeveloper-Reconstruction/<version> (+contact; obeys robots.txt)`.
* `404`/`410` → skip. `401`/`403`/redirect-to-login → `SkipReason("access_controlled")`, **never**
  bypassed. `429` → back off once, then stop the host. `5xx` → one retry with delay, then skip.

### 6.6 JavaScript-heavy pages

`wait_until="domcontentloaded"`, then a **bounded** settle: wait for `networkidle` with a ≤2 s cap plus
one animation frame, never for a fixed long timeout. Then classify:

* **Server-rendered** — body text ≥ 200 chars and ≥ 1 landmark or heading → normal extraction.
* **JS-app shell** — body text < 200 chars *and* a root element with no children (SPA mount point) →
  record `gaps: [{reason: "js_only"}]` and extract only what exists. Do **not** infer a layout from an
  empty shell; do **not** start clicking to force rendering in MVP.
* **Infinite scroll / lazy images** — record `collections[].items` as a floor ("at least N"), and mark
  `basis: "observed"` with a note; scrolling is out of scope for MVP.

### 6.7 Authentication, CAPTCHAs, paywalls

Detected, recorded, and **never** worked around: presence of `input[type=password]`, a
`401`/`302 → /login`, reCAPTCHA/hCaptcha markers (`g-recaptcha`, `h-captcha`, `cf-challenge`,
`/cdn-cgi/challenge-platform/`), `robots` disallow, `402`/paywall markers, or an interstitial. The
affected subtree is dropped and appears in `gaps[]` with `impact`. The user is told the reconstruction
is partial and which areas are missing. No credential entry, no cookie injection, no captcha solving,
no headless-detection evasion.

### 6.8 Failure and partial-inspection behaviour

| Situation | Behaviour |
|---|---|
| DNS failure / refused connection | abort with human-readable reason; no spec, no generation |
| Landing page 4xx/5xx | abort (nothing to reconstruct) |
| robots denies the landing page | abort with the rule that blocked it |
| Some pages fail | partial spec, `gaps[]` per page, generation proceeds if `identity` + ≥1 page are valid |
| Spec validator hard error | no generation; report the failing rule |
| Projection fails `validate_plan` preconditions | no generation; report the constraint (this is a bug in the projector, not in the user's site) |
| Generation fails post-projection | existing `_stage_failed` behaviour, unchanged |

---

## 7. Integration design

### 7.1 Where it plugs in

One new module in front of the existing entry — `site_recon/` (PROPOSED), exposing:

```python
def reconstruct(url, *, authorize, limits=None) -> ReconstructionResult
```

`ReconstructionResult` = `{spec, projection, spec_errors, spec_warnings, project_ok, project_root}`.
`reconstruct()` ends by calling `Orchestrator().build_project(projection.description)`. It does not
import a generator, does not write into `output/` itself, and does not touch `core/` or `agents/`.

CLI (PROPOSED, later phase): `python main.py --url https://example.com` — a flag on the existing
entry, so the text path (`python main.py "notes app"`) is bit-identical.

### 7.2 The projection is a **constrained** transformation

Because `validate_plan` is lexical (Appendix A.3), the projector must guarantee three properties, each
of which becomes a unit test:

1. **Primary noun lead.** `infer_resource(description)` must equal the spec's primary entity (or the
   site's category noun). Achieved by starting the description with that noun phrase and avoiding the
   `ignored` word list in `core/project_contract.py:51`.
2. **No uncovered plurals.** `uncovered_request_entities(description, spec_resources)` must be `[]`.
   Achieved by phrasing the description with **singular** entity names ("an event record", "an event
   list") and never with plurals the entity model lacks. This is why the naive paraphrase failed:
   "events, success stories and downloads" produced `['event','story','download']`.
3. **Project type intent.** `classify_project_type(description)` must be the intended type. It is
   keyword-driven (`FRONTEND_WORDS`/`BACKEND_WORDS`, default `full_stack`), so the projector emits the
   right words deliberately ("with a Django REST API backend and a React frontend" for `full_stack`;
   frontend-only wording for a site with no data surfaces).

Additionally: `project_name` must match `[A-Za-z0-9][A-Za-z0-9 _-]{0,79}` — derived from the site
title, sanitised, with a deterministic fallback.

### 7.3 Choosing the entity model

| Observation in spec | Projection |
|---|---|
| ≥1 entity with `crud_evidence.list` and (create or edit or delete) | `full_stack`, `scaffold: "crud"` — the existing tabbed app, **the only shape the shell can render today** |
| Entities with `list` only | `full_stack` + `crud` (read-heavy), unless we add a read-only mode |
| No entities (pure marketing/docs site) | **Blocked on Phase 6.** Today the pipeline would invent a `document` resource and produce a tabbed CRUD app. The projector must report this honestly rather than ship a misleading reconstruction. |

This table is the honest answer to "can it reconstruct website X". For python.org the answer today is:
*it would produce a CRUD-shaped app over invented resources, not a site.* That is a shell limitation,
not a crawler one, and it is the first roadmap item.

### 7.4 Sidecar the generators will eventually consume (PROPOSED, Phase 5+)

`WebsiteSpec.design` and `WebsiteSpec.information_architecture` have no consumer in the current
pipeline. The intended path, in order of increasing invasiveness:

1. **Copy-level (no source change to generators):** add `APP_SUBTITLE`, `PAGE_LABELS` and a generated
   `src/appConfig.js` body derived from `identity`/`pages` — the shell already reads this file
   (`agents/frontend_runtime.py:350`), so a reconstructed title/subtitle/labels are achievable without
   touching the shell.
2. **Token-level (small change):** emit `frontend/src/tokens.css` with CSS custom properties derived
   from `design.palette_roles`/`type_scale`, import it from `App.css`. Requires the `:root` layer that
   does not exist today (`agents/domain_generator.py:1245`), plus a `check_app_shell` assertion.
3. **Page-level (large change):** a page-shaped shell with a route table built from
   `information_architecture`, gated on the Phase 6 decision. This is where a genuine multi-page
   reconstruction becomes possible.

### 7.5 Text-to-app stays intact

`build_project(str)` signature unchanged; `ManagerAgent.plan_project` unchanged; `validate_plan`
unchanged; no new required argument anywhere. The reconstruction mode is additive and enters through
the same funnel. Regression guard: the existing test suites (`test_domain.py`, `test_smoke.py`,
`test_scaffold.py`, `test_reliability.py`, `test_router.py`) must pass untouched.

---

## 8. Phased roadmap

**Phase 2 — Inspection core (no generation).** `UrlGuard` + `Politeness` + `Frontier` +
`PageInspector`, writing `PageFacts` for ≤5 pages of one site. Acceptance: a JSON dump and a screenshot
per page; private-address corpus rejected; robots denial respected; canonicalisation (fragment, slash,
case) proven with tests.

**Phase 3 — Spec assembly + validation.** `DesignExtractor`, `AssetIndex`, `SpecAssembler`,
`SpecValidator`, emitting `website_spec.json`. No LLM. Acceptance: schema-valid spec with
`provenance_summary`; every `observed` claim has evidence; validator rejects a hand-crafted spec with a
baseless `observed` claim.

**Phase 4 — Semantic layer.** `SiteAnalyst` (LLM via `AIRouter`, new `"site_analyst"` entry) producing
`identity.purpose`, component taxonomy and `entities[]`, with evidence citation and
inferred/observed separation. Acceptance: analyst output rejected when it cites a page not in the spec;
`inferred_fields` ratio below threshold on 3 real sites.

**Phase 5 — Projection + convergence (the MVP).** `SpecProjector` + `reconstruct()` calling the real
`build_project`. Acceptance: one URL → a validated spec → a built `output/<name>/` project with a
passing `validator` + `SmokeTester` run; the three projection invariants unit-tested; text-to-app
regression suite green.

**Phase 6 — Frontend fidelity decision (blocking for real reconstruction).** Choose and implement one:
(a) page-shaped shell + route table, (b) a "static site" mode that renders section blocks instead of a
resource CRUD table, or (c) accept the resource projection and scope the feature to data-oriented sites
only. Until this is decided, the feature reconstructs *applications*, not *websites*.

**Phase 7 — Visual fidelity.** `tokens.css` from `design`, asset mirroring with licences, responsive
rules from measured breakpoints, and an F19-style browser check that asserts the reconstructed page
has the expected sections/landmarks (optical diff explicitly out of scope).

**Phase 8 — Hardening.** Interaction probing, sitemap-scale crawls, multi-run flake measurement,
adversarial URL corpus (redirect-to-metadata, DNS rebinding, `data:` navigations), and a documented
"partial reconstruction" report format.

---

## 9. Risks and technical uncertainties

| # | Risk | Evidence | Mitigation |
|---|---|---|---|
| 1 | **The shell cannot express a website.** Reconstruction output would be a tabbed CRUD app over invented resources. | `frontend_runtime.app_source` has no router; `wants_crud_scaffold` returns `True` for `full_stack`; blueprint derives pages from resources only. **VERIFIED by reading + grep.** | Phase 6 decision before promising fidelity; MVP scoped to data-oriented sites. |
| 2 | **A URL as a request corrupts the domain contract.** | **VERIFIED**: `infer_resource("https://www.python.org/") == "http"`. | Projection invariants (7.2) + tests; never pass a raw URL to `build_project`. |
| 3 | **Lexical entity coverage rejects correct plans.** | **VERIFIED**: naive paraphrase → `uncovered = ['reproduce','page','event','story','download']`. | Singular-noun projection; assert `uncovered_request_entities(...) == []` before generation. |
| 4 | **SSRF via redirect or subresource.** The browser, not our code, performs the fetch. | Design analysis; no guard exists today. | Request-interception enforcement (6.3), not URL-boundary validation only. |
| 5 | **DNS rebinding** between validation and navigation. | Standard evasion; Playwright cannot pin IPs. | Resolve-per-request with a short TTL, abort on private answers, cap crawl duration; accept residual risk and document it. |
| 6 | **`robots.txt` misparse flips the feature off or on wrongly.** | **VERIFIED**: naive line scan wrongly banned python.org's root; group-aware parse fixed it. | stdlib `RobotFileParser` only; tested against a fixture with hostile UA groups. |
| 7 | **Canonicalisation drift re-crawls the same document.** | **VERIFIED**: `#content` re-visited as a "page", 134 → 147 link counts. | Canonicalisation stage with tests; fragment stripped, trailing slash policy fixed. |
| 8 | **No design-token layer to receive extracted design.** | **VERIFIED**: no `--color`/`--font` custom properties in `agents/`. | Tokens are a new artifact (7.4 step 2), not an existing integration. |
| 9 | **JS-heavy/SPA sites yield an empty shell.** | Real-world expectation; probe only tested a server-rendered site. | Bounded settle + `js_only` gap + refuse to infer from emptiness. |
| 10 | **LLM analyst hallucinating structure.** | The existing pipeline already fights this (`validate_plan`, `validate_architecture`, `frontend_shell`). | Evidence citation as a schema constraint, not a prompt instruction; `inferred` basis must be labelled; ratio threshold. |
| 11 | **Wall-clock and disk cost.** Staging already tries three disks for 3 GB headroom. | `f19_browser/staging.py:MIN_FREE_BYTES`, `default_work_root()`. | Crawl limits are independent of staging; jobs run sequentially; `node_modules` store reused by manifest hash. |
| 12 | **Provider flakiness** during analysis (Groq primary, Gemini fallback, `ProviderError`). | `core/providers/router.py`. | Analysis is retryable and evidence-bound: a failed analyst degrades to a factual-only spec (no entities) and the projector refuses to generate rather than guessing. |
| 13 | **Copyright/ToS of reconstructed content.** Copy text is a real legal surface. | — | Projection uses structure and short labels; long prose is not mirrored in MVP; document the user's authorization responsibility at the CLI. |
| 14 | **Uncertainty: is "reconstruction" even the right product for a docs site?** | python.org has 215 links, 5 `h1`s, no `<main>`, and 10 external hosts — its identity is *links*, not *data*. | Phase 6 decision (c) exists for this reason. |

---

## 10. Minimum viable end-to-end milestone

**Goal:** prove the seam, not the visual fidelity.

```
python -m site_recon https://<authorized-public-site>/     (PROPOSED CLI, Phase 5)
  → spec: f21_out/<host>/website_spec.json        (schema-valid, evidence-backed)
  → projection: f21_out/<host>/projection.json    (description + entities + invariants)
  → build: output/<Project Name>/                 (EXISTING pipeline, unchanged)
  → verification: validator + SmokeTester green, F19-style browser pass
```

**Definition of done (all must hold):**

1. ≤12 pages, depth ≤2, ≤180 s, one host, robots obeyed, every skip recorded in `gaps[]`.
2. `website_spec.json` passes `SpecValidator` with zero hard errors; `provenance_summary` present.
3. Every `observed` semantic claim resolves to an evidence entry pointing at a page that exists.
4. The three projection invariants hold **as unit tests**, not as observations:
   `infer_resource(desc)` is the intended noun; `uncovered_request_entities(desc, resources) == []`;
   `classify_project_type(desc)` is the intended type.
5. `Orchestrator.build_project(desc)` returns `True` and `output/<name>/` contains a frontend that
   imports `./App.css` (i.e. passes `agents/frontend_shell.canonical_shell_errors`).
6. `ProjectValidatorAgent.validate(...)` and `SmokeTester.run(...)` both pass on the generated project.
7. `main.py "notes app"` behaviour is byte-identical to today (text-to-app regression suite green).
8. The run reports honestly which parts were **not** reproduced (link-only pages, JS-only pages,
   auth-walled pages, missing entities).

**Non-goals for the MVP:** multi-page rendering, asset mirroring, token-faithful styling, interaction
cloning, sitemap-wide crawls, authenticated areas, visual diffing.

---

## Appendix A — Evidence log (VERIFIED)

### A.1 Environment

```
playwright 1.65.2
chromium launch via f19_browser.browser_context(headless=True) → OK ("ok" from a data: URL)
```
No browser download was needed: the harness prefers system `msedge`/`chrome`.

### A.2 External inspection probe (reuses the F19 browser layer unchanged)

Command: `venv/Scripts/python.exe f21_audit/probe_capability.py` (default `https://www.python.org/`).
Output: `f21_audit/probe/spec_probe.json`, `f21_audit/probe/shots/page1.png`, `page2.png`.
Script: `f21_audit/probe_capability.py` (throwaway; imported by nothing; 2 requests; 1 s delay).

```
robots.txt  200, group-aware parse → can_fetch_root: true, /webstats/ false, /~guido/orlijn/ false
page 1      https://www.python.org/            200  3.52 s
            title "Welcome to Python.org", lang en
            landmarks header 1 nav 2 main 0 footer 1 section 1 aside 0
            24 headings (5× h1 — heading-order anomaly), 215 links / 134 internal / 10 external hosts
            1 form (GET /search/, input[type=search][name=q], label "Search This Site")
            1 table (1 row, no th), 28 ul / 170 li, 1 img (with alt, 580×164), 5 stylesheets
            palette rgb(102,102,102)×91, rgba(51,51,51,.9)×52, rgb(55,118,171)×23, rgb(255,211,67)×19
            fonts   SourceSansProRegular…×231
            h1 sample: 21px / weight 400 / rgb(255,211,67)
            button sample: 16px / bg rgb(43,91,132) / radius 6px
            overflow: 1280/1280 (none), mobile 390/390 (none)
page 2      https://www.python.org/#content    fragment re-visit (NOT a new document)
            → 147 internal links vs 134 on the same DOM: canonicalisation defect in the probe
total       10.7 s, 2 pages, 24 headings, 2 forms, 281 internal links, 2 images, 20 palette entries
```

**What this proves:** the existing browser context, screenshot capture, computed-style/palette/font
extraction, form census, link census and responsive measurement all work against an arbitrary public
site with no new dependencies. **What it does not prove:** crawling, spec assembly, projection, or
generation from a URL. None of those exist.

### A.3 Planner-contract boundary probe (the integration fact)

```
URL-only request: 'https://www.python.org/'
  classify_project_type -> full_stack
  infer_resource        -> http          ← the domain contract would be built around "http"
  requested_entities    -> ['http']
  wants_crud_scaffold   -> True

Naive paraphrase: "Rebuild an independent application that reproduces the observable structure of
python.org: a documentation site with pages, navigation, a site search form, events, success stories
and downloads."
  classify_project_type -> full_stack
  infer_resource        -> rebuild
  requested_entities    -> ['reproduce','page','event','story','download']
  validate_resources([document]) ok
  uncovered_request_entities -> ['reproduce','page','event','story','download']   ← plan would be rejected
```

### A.4 Source files that were read for this report (no modifications)

`main.py`, `core/orchestrator.py`, `core/project_contract.py`, `core/domain.py`,
`core/project_workspace.py`, `core/smoke.py`, `core/requirements.py`, `core/ai_client.py`,
`core/context_manager.py`, `core/memory.py`, `core/providers/router.py`, `agents/manager.py`,
`agents/planner.py`, `agents/architecture.py`, `agents/validator.py`, `agents/frontend_runtime.py`,
`agents/frontend_shell.py`, `agents/domain_generator.py` (CSS + shell), `agents/template_generator.py`
(CSS), `f19_browser/{__init__,browser,servers,staging,api,results,contracts,run}.py`.

Grep results worth keeping: no `urlparse` in `core/`/`agents/`/`main.py`; no `ipaddress` /
`is_private` / `is_loopback` anywhere in application code; no CSS custom properties (`--color`,
`--space`, `--radius`, `--font`) in `agents/`; no `react-router` / `Router` / `window.location` in
`agents/frontend_runtime.py`.

### A.5 Artifacts

* New, additive only: `F21_WEBSITE_RECONSTRUCTION_PHASE1.md` (this report),
  `f21_audit/probe_capability.py`, `f21_audit/probe/spec_probe.json`, `f21_audit/probe/shots/*.png`.
* Untouched: every file under `core/`, `agents/`, `f19_browser/`, `f18_audit/`, `f19_*`, `f20_audit/`,
  and all prior F17–F20 reports.
* No commit, no deployment, no running process left behind.
