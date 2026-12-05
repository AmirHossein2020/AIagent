# Website specification: Simon Willison’s Weblog

- source: `https://simonwillison.net/`
- entry: `https://simonwillison.net/`  ·  origin: `https://simonwillison.net`
- reconstruction id: `rec-b09ec84fd46c`  ·  spec_version: 1.0
- built from inspection: `C:\Users\Lenovo\tutorial\Python\Python_app\AIagent\b24_audit\blog_simon\inspection\inspection.json`
- inspected: 2026-12-02T07:13:12+00:00 → 2026-12-02T07:14:26+00:00 (74.38 s)
- pages: 7  ·  components: 3  ·  facts: 26 observed / 58 inferred / 10 unknown  ·  evidence per observed claim: 1.0
- validation: valid, 2 warning(s)

## Identity

- **title**: Simon Willison’s Weblog
- **purpose**: form_site _(inferred, confidence 0.4)_ — 4 of 7 pages classified as form by structural signals
- **audience**:  _(unknown: no semantic model in Phase 3; audience inference belongs to Phase 4's analyst)_
- **language**: en-gb

## Coverage and limitations
- pages inspected 7, failed 1, skipped 190, blocked requests 4
- limits: pages<=8, depth<=1, deadline 180.0 s  ·  hits: pages
- gaps by reason: absent×15, binary×1, cross_origin×90, depth×84, page_failed×1, page_limit×15, request_failed×227

## Page inventory

| id | depth | route | title | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-root` | 0 | `/` | Simon Willison’s Weblog | — | 5 | 1 | 2 |
| `page-about` | 1 | `/about/` | About Simon Willison | page-root | 4 | 0 | 3 |
| `page-newsletters` | 1 | `/newsletters/` | Newsletters - Simon Willison's Weblog | page-root | 4 | 0 | 3 |
| `page-tags-claude-mythos-fable` | 1 | `/tags/claude-mythos-fable/` | Simon Willison on claude-mythos-fable | page-root | 4 | 1 | 3 |
| `page-tags-claude` | 1 | `/tags/claude/` | Simon Willison on claude | page-root | 4 | 1 | 3 |
| `page-tags-datasette-lite` | 1 | `/tags/datasette-lite/` | Simon Willison on datasette-lite | page-root | 4 | 1 | 3 |
| `page-tags-datasette` | 1 | `/tags/datasette/` | Simon Willison on datasette | page-root | 4 | 1 | 3 |

### `page-root` — https://simonwillison.net/

- **purpose**: listing _(inferred, confidence 0.45)_ — a list of five or more linked items
- **layout**: content -> hero -> content -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 0  ·  status 200  ·  parent —
  - section 0 `div` role=content text=137 links=11 → `section-content-h1-simon-willison-s-weblog` heading='h1: Simon Willison’s Weblog'
  - section 1 `div` role=hero text=168 links=1 → `section-content`
  - section 2 `div` role=content text=0 links=0 → `section-content`
  - section 3 `div` role=content text=29986 links=457 heading='h2: Entries Links Quotes Notes Guides Elsewhere'
  - section 4 `div` role=content text=147 links=27 → `section-content`
- form `GET https://simonwillison.net/search/` (2 controls): input[search]=q, input[submit]
- list:ul items=4 shape=['a']
- list:ul items=3 shape=['a']
- list:ul items=6 shape=['strong']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/blog_simon/inspection/simonwillison.net-d0.png`

### `page-about` — https://simonwillison.net/about/

- **purpose**: listing _(inferred, confidence 0.45)_ — a list of five or more linked items
- **layout**: content -> hero -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=34 links=2 → `section-content-h1-simon-willison-s-weblog` heading='h1: Simon Willison’s Weblog'
  - section 1 `div` role=hero text=168 links=1 → `section-content`
  - section 2 `div` role=content text=4970 links=40 heading='h2: About me'
  - section 3 `div` role=content text=147 links=27 → `section-content`
- list:ul items=3 shape=['a']
- list:ul items=29 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/blog_simon/inspection/simonwillison.net-about-d1.png`

### `page-newsletters` — https://simonwillison.net/newsletters/

- **purpose**: listing _(inferred, confidence 0.45)_ — a list of five or more linked items
- **layout**: content -> hero -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=34 links=2 → `section-content-h1-simon-willison-s-weblog` heading='h1: Simon Willison’s Weblog'
  - section 1 `div` role=hero text=168 links=1 → `section-content`
  - section 2 `div` role=content text=2155 links=28 heading='h2: Newsletters'
  - section 3 `div` role=content text=147 links=27 → `section-content`
- list:ol items=10 shape=['a', 'div']
- list:ul items=7 shape=[]
- list:ul items=5 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/blog_simon/inspection/simonwillison.net-newsletters-d1.png`

### `page-tags-claude-mythos-fable` — https://simonwillison.net/tags/claude-mythos-fable/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> hero -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=34 links=2 → `section-content-h1-simon-willison-s-weblog` heading='h1: Simon Willison’s Weblog'
  - section 1 `div` role=hero text=168 links=1 → `section-content`
  - section 2 `div` role=content text=35588 links=439 heading='h2: 51 posts tagged “claude-mythos-fable”'
  - section 3 `div` role=content text=147 links=27 → `section-content`
- form `GET https://simonwillison.net/search/` (3 controls): input[search]=q, input[submit], input[hidden]=tag
- list:ul items=3 shape=['a']
- list:ol items=10 shape=[]
- list:ul items=3 shape=['strong']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/blog_simon/inspection/simonwillison.net-tags-claude-mythos-fab-d1.png`

### `page-tags-claude` — https://simonwillison.net/tags/claude/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> hero -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=34 links=2 → `section-content-h1-simon-willison-s-weblog` heading='h1: Simon Willison’s Weblog'
  - section 1 `div` role=hero text=168 links=1 → `section-content`
  - section 2 `div` role=content text=30525 links=440 heading='h2: 331 posts tagged “claude”'
  - section 3 `div` role=content text=147 links=27 → `section-content`
- form `GET https://simonwillison.net/search/` (3 controls): input[search]=q, input[submit], input[hidden]=tag
- table rows=4 columns=['', 'first C', 'new C', 'rusqlite', 'sqlite-loadable']
- list:ul items=4 shape=[]
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/blog_simon/inspection/simonwillison.net-tags-claude-d1.png`

### `page-tags-datasette-lite` — https://simonwillison.net/tags/datasette-lite/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> hero -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=34 links=2 → `section-content-h1-simon-willison-s-weblog` heading='h1: Simon Willison’s Weblog'
  - section 1 `div` role=hero text=168 links=1 → `section-content`
  - section 2 `div` role=content text=22651 links=432 heading='h2: 28 posts tagged “datasette-lite”'
  - section 3 `div` role=content text=147 links=27 → `section-content`
- form `GET https://simonwillison.net/search/` (3 controls): input[search]=q, input[submit], input[hidden]=tag
- list:ul items=29 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/blog_simon/inspection/simonwillison.net-tags-datasette-lite-d1.png`

### `page-tags-datasette` — https://simonwillison.net/tags/datasette/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> hero -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=34 links=2 → `section-content-h1-simon-willison-s-weblog` heading='h1: Simon Willison’s Weblog'
  - section 1 `div` role=hero text=168 links=1 → `section-content`
  - section 2 `div` role=content text=21109 links=312 heading='h2: 1,584 posts tagged “datasette”'
  - section 3 `div` role=content text=147 links=27 → `section-content`
- form `GET https://simonwillison.net/search/` (3 controls): input[search]=q, input[submit], input[hidden]=tag
- list:ul items=3 shape=['a']
- list:ul items=6 shape=['strong']
- list:ul items=4 shape=['code']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/blog_simon/inspection/simonwillison.net-tags-datasette-d1.png`

## Components

| id | kind | pages | appears on | grouping | shape |
|---|---|---|---|---|---|
| `section-hero` | hero | 7 | `page-about`, `page-newsletters`, `page-root`, `page-tags-claude`, `page-tags-claude-mythos-fable`, `page-tags-datasette` | — | div |
| `section-content` | content | 7 | `page-about`, `page-newsletters`, `page-root`, `page-tags-claude`, `page-tags-claude-mythos-fable`, `page-tags-datasette` | — | ul |
| `section-content-h1-simon-willison-s-weblog` | content | 6 | `page-about`, `page-newsletters`, `page-tags-claude`, `page-tags-claude-mythos-fable`, `page-tags-datasette`, `page-tags-datasette-lite` | — | div |

## Design system

- **text_primary**: #000000
- **surface**: #fdfdfd
- **accent**: #ffffff

| colour | uses | pages |
|---|---|---|
| #0303bb | 1625 | 7 |
| #000000 | 1600 | 7 |
| #666666 | 492 | 7 |
| #ffffff | 425 | 7 |
| #ede3f1 | 111 | 5 |
| #8148a3 | 62 | 5 |
| #3a506b | 14 | 7 |
| #fdfdfd | 12 | 7 |
| #9c1f6e | 11 | 4 |
| #fce8f3 | 10 | 3 |
| #2a405b | 6 | 6 |
| #d4e2ee | 6 | 6 |

- shared colours (≥ half the pages): #0303bb, #000000, #666666, #ffffff, #ede3f1, #8148a3, #3a506b, #fdfdfd, #9c1f6e, #2a405b, #d4e2ee
- page-specific colours: 7

| font stack | uses | pages |
|---|---|---|
| "Helvetica Neue", helvetica, sans-serif | 4140 | 7 |
| georgia, serif | 85 | 7 |
| Arial | 20 | 7 |

| role | size | weight | family |
|---|---|---|---|
| body | 16px | 400 | "Helvetica Neue", helvetica, sans-serif |
| h1 | 16px | 400 | "Helvetica Neue", helvetica, sans-serif |
| h2 | 22.4px | 700 | "Helvetica Neue", helvetica, sans-serif |
| h3 | 19.2px | 700 | "Helvetica Neue", helvetica, sans-serif |
| p | 16px | 400 | "Helvetica Neue", helvetica, sans-serif |
| a | 16px | 400 | "Helvetica Neue", helvetica, sans-serif |
| button | 13.3333px | 400 | Arial |
| input | 16px | 400 | Arial |
| li | 14.4px | 400 | "Helvetica Neue", helvetica, sans-serif |

- radii: 3px×82, 5px×45, 4px×9, 8px×5, 6px×1
- **breakpoints**: ["(max-width: 480px)", "(max-width: 800px)", "(max-width: 940px) and (min-width: 801px)", "(prefers-color-scheme: dark)"] — media conditions read from CSSOM; layout thresholds are not inferred from them
- **dark mode**:  _(unknown: color-scheme preference was not measured; Phase 2 reads rendered styles only)_

## Assets (references only)

- images 57, stylesheets 4, icons 0, font files 0, font families 0
  - `https://docs.datasette.io/en/latest/_images/many-to-many-table.webp` alt='A movies table in Datasette. A column headed "people via movie_actors" shows each movie\'s actors as pills split in two, such as "Sigourney Weaver | Ripley", and a column headed "genres via movie_genres" shows plain pills such as "Science fiction".' pages=2
  - `https://img.youtube.com/vi/9RKrSF9d2SE/maxresdefault.jpg` alt='Visit Three LLM inflection points in twelve months' pages=1
  - `https://img.youtube.com/vi/izuAcwXLDso/maxresdefault.jpg` alt="Visit Lenny's Podcast: Coding is solved—now what do we do?" pages=1
  - `https://raw.githubusercontent.com/datasette/datasette-charts-pie/refs/heads/main/screenshots/donut.png` alt='Donut chart' pages=2
  - `https://raw.githubusercontent.com/datasette/datasette-charts-pie/refs/heads/main/screenshots/pie.png` alt='Pie chart' pages=2
  - `https://raw.githubusercontent.com/datasette/datasette-charts-pie/refs/heads/main/screenshots/rose.png` alt='Rose chart' pages=1

## Interactions

- forms 5, candidates 7, controls: aria_controls 0, aria_expanded 0, buttons 12, contenteditable 0, details 0, dialog_like 0
- links: 2367 total, 1779 internal, 44 external hosts
- unobserved: no control was activated: clicks, toggles and menus are counted, never exercised
- unobserved: no form was submitted, so validation behaviour and error surfaces are unobserved
- unobserved: client-side state transitions (tabs, modals, accordions) are unobserved
- unobserved: hover, focus and disabled visual states were not measured
- unobserved: sorting, filtering, search and pagination behaviour is unobserved
- unobserved: authenticated and access-controlled areas were not inspected

## Information architecture

- primary navigation: 0 destination(s)
- footer navigation: 0 destination(s)
- page parents: `page-about` (top level), `page-newsletters` (top level), `page-root` (top level), `page-tags-claude` (top level), `page-tags-claude-mythos-fable` (top level), `page-tags-datasette` (top level), `page-tags-datasette-lite` (top level)

## Cross-page analysis

- thresholds: {"max_components": 40, "max_conflicts": 25, "nav_similarity": 0.8, "shared_token_ratio": 0.5}
- navigation regions shared across pages: 0
- navigation regions on a single page: 2
- near-duplicate page groups: 0
- conflicting observations: 0

## Gaps (first 25)

- [request_failed] `https://static.simonwillison.net/static/2026/ladybird-ffmpeg.webp` — inspection stage unknown failed
- [request_failed] `https://img.youtube.com/vi/izuAcwXLDso/maxresdefault.jpg` — inspection stage unknown failed
- [request_failed] `https://raw.githubusercontent.com/datasette/datasette-charts-pie/refs/heads/main/screenshots/pie.png` — inspection stage unknown failed
- [request_failed] `https://raw.githubusercontent.com/datasette/datasette-charts-pie/refs/heads/main/screenshots/donut.png` — inspection stage unknown failed
- [request_failed] `https://raw.githubusercontent.com/datasette/datasette-charts-pie/refs/heads/main/screenshots/sunburst.png` — inspection stage unknown failed
- [request_failed] `https://raw.githubusercontent.com/datasette/datasette-charts-pie/refs/heads/main/screenshots/rose.png` — inspection stage unknown failed
- [request_failed] `https://img.youtube.com/vi/9RKrSF9d2SE/maxresdefault.jpg` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/w8.34391e995a.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/wk.51d0bf24f9.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/yp.453fad2549.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/2n2.c433f271cf.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/9n.89e50bb951.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/y.c9aca1fec3.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/u8.a3f0cffc8c.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/g.d0d222ba68.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/m6.625254b1b2.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/cw.4e22525b89.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/o0.0efd35946e.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/t1.c3cf98c659.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/6tl.e1375bf83e.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/js/c.bc33b0c679.js` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/theme/main.08ccfa16c3c254783ee9.css` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/css/p.3e562aad68.css` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/css/f.13c17d3c25.css` — inspection stage unknown failed
- [request_failed] `https://substackcdn.com/bundle/static/css/rux.c7f153ca44.css` — inspection stage unknown failed

## Validation

- result: valid

| severity | code | path | message |
|---|---|---|---|
| warning | coverage.blocked_requests | `$.analysis.coverage.blocked_requests` | 4 request(s) were refused by the address policy |
| warning | coverage.limited | `$.limits.limits_hit` | the inspection stopped at its limits: pages |

## Artifacts

- inspection: `C:\Users\Lenovo\tutorial\Python\Python_app\AIagent\b24_audit\blog_simon\inspection\inspection.json`
- specification: `website_spec.json`
- validation: `validation.json`
- summary: `website_spec.md`

