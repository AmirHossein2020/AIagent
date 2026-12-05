# Website specification: The web framework for perfectionists with deadlines | Django

- source: `https://www.djangoproject.com/`
- entry: `https://www.djangoproject.com/`  ·  origin: `https://www.djangoproject.com`
- reconstruction id: `rec-543bc46e18a1`  ·  spec_version: 1.0
- built from inspection: `C:\Users\Lenovo\tutorial\Python\Python_app\AIagent\b24_audit\corporate_django\inspection\inspection.json`
- inspected: 2026-12-02T07:12:02+00:00 → 2026-12-02T07:13:07+00:00 (65.2 s)
- pages: 8  ·  components: 4  ·  facts: 22 observed / 190 inferred / 18 unknown  ·  evidence per observed claim: 1.0
- validation: valid, 2 warning(s)

## Identity

- **title**: The web framework for perfectionists with deadlines | Django
- **purpose**: form_site _(inferred, confidence 0.4)_ — 8 of 8 pages classified as form by structural signals
- **audience**:  _(unknown: no semantic model in Phase 3; audience inference belongs to Phase 4's analyst)_
- **language**: en

## Coverage and limitations
- pages inspected 8, failed 0, skipped 169, blocked requests 0
- limits: pages<=8, depth<=1, deadline 180.0 s  ·  hits: pages
- gaps by reason: absent×15, binary×1, cross_origin×90, depth×64, inaccessible×8, nofollow×9, page_limit×5

## Page inventory

| id | depth | route | title | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-root` | 0 | `/` | The web framework for perfectionists… | — | 3 | 1 | 3 |
| `page-community` | 1 | `/community/` | Django Community \| Django | page-root | 11 | 1 | 3 |
| `page-download` | 1 | `/download/` | Download Django \| Django | page-root | 14 | 1 | 2 |
| `page-foundation` | 1 | `/foundation/` | About the Django Software Foundation… | page-root | 14 | 1 | 3 |
| `page-fundraising` | 1 | `/fundraising/` | Support Django \| Django | page-root | 12 | 2 | 4 |
| `page-sponsor` | 1 | `/sponsor/` | Sponsor Django \| Django | page-root | 5 | 1 | 3 |
| `page-start-overview` | 1 | `/start/overview/` | Django overview \| Django | page-root | 5 | 1 | 3 |
| `page-weblog` | 1 | `/weblog/` | News & Events \| Django | page-root | 3 | 1 | 3 |

### `page-root` — https://www.djangoproject.com/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 0  ·  status 200  ·  parent —
  - section 0 `div` role=content text=688 links=1 heading='h1: Meet Django'
  - section 1 `div` role=content text=65 links=2 heading='h2: Join the Community'
  - section 2 `a` role=content text=11 links=0 → `section-content`
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=q, input[hidden]=category, button[submit]
- list:ul items=10 shape=['a']
- list:ul items=1 shape=['a']
- list:ul items=3 shape=['h4', 'p', 'span']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-d0.png`

### `page-community` — https://www.djangoproject.com/community/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> cta -> content -> cta -> content -> cta -> content -> form -> collection -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `h1` role=content text=9 links=0
  - section 1 `h2` role=content text=8 links=0
  - section 2 `div` role=cta text=46 links=2 heading='h3: Forum - Post a question'
  - section 3 `h2` role=content text=20 links=0
  - section 4 `div` role=cta text=17 links=1 heading='h3: Package Ecosystem'
  - section 5 `h2` role=content text=12 links=0
  - section 6 `div` role=cta text=59 links=3 heading='h3: Report an issue'
  - section 7 `h2` role=content text=16 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=q, input[hidden]=category, button[submit]
- list:ul items=10 shape=['a']
- list:ul items=6 shape=['h2', 'div']
- list:ul items=2 shape=['strong']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-community-d1.png`

### `page-download` — https://www.djangoproject.com/download/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> content -> content -> content -> content -> content -> content -> content -> content -> content -> content -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `h1` role=content text=17 links=0
  - section 1 `p` role=content text=198 links=2
  - section 2 `h2` role=content text=41 links=0
  - section 3 `p` role=content text=93 links=2
  - section 4 `p` role=content text=14 links=0
  - section 5 `pre` role=content text=35 links=0
  - section 6 `p` role=content text=8 links=0
  - section 7 `pre` role=content text=31 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=q, input[hidden]=category, button[submit]
- table rows=4 columns=['Release Series', 'Latest Release', 'End of mainstream support1', 'End of extended support2']
- table rows=4 columns=['Release Series', 'Release Date', 'End of mainstream support1', 'End of extended support2']
- table rows=21 columns=['Release Series', 'Latest Release', 'End of mainstream support1', 'End of extended support2']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-download-d1.png`

### `page-foundation` — https://www.djangoproject.com/foundation/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> content -> collection -> content -> content -> content -> content -> content -> content -> content -> content -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `h1` role=content text=36 links=0
  - section 1 `p` role=content text=280 links=0
  - section 2 `p` role=content text=30 links=0
  - section 3 `ul` role=collection text=292 links=0 → `section-collection`
  - section 4 `h2` role=content text=19 links=1
  - section 5 `p` role=content text=244 links=2
  - section 6 `h2` role=content text=20 links=1
  - section 7 `p` role=content text=292 links=2
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=q, input[hidden]=category, button[submit]
- table rows=13 columns=[]
- table rows=12 columns=[]
- list:ul items=10 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-foundation-d1.png`

### `page-fundraising` — https://www.djangoproject.com/fundraising/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> content -> content -> content -> content -> collection -> content -> content -> collection -> hero -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `h1` role=content text=39 links=0
  - section 1 `p` role=content text=63 links=1
  - section 2 `div` role=content text=426 links=0 heading='h3: Help us make it happen:'
  - section 3 `hr` role=content text=0 links=0
  - section 4 `section` role=content text=194 links=2 heading='h2: Corporate sponsorship'
  - section 5 `h2` role=content text=18 links=0
  - section 6 `ul` role=collection text=252 links=3 → `section-collection`
  - section 7 `h2` role=content text=43 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=q, input[hidden]=category, button[submit]
- form `POST https://www.djangoproject.com/fundraising/` (5 controls): input[hidden]=csrfmiddlewaretoken, select[select-one]=interval, select[select-one]=amount, input[hidden]=captcha, input[submit]
- list:ul items=10 shape=['a']
- list:ul items=3 shape=['strong']
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-fundraising-d1.png`

### `page-sponsor` — https://www.djangoproject.com/sponsor/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: hero -> content -> hero -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=hero text=811 links=7 heading='h1: Your business runs on Django. Help Django thrive.'
  - section 1 `section` role=content text=2062 links=18 heading='h2: A partnership for every stage.'
  - section 2 `section` role=hero text=527 links=3 heading='h2: Be seen where Django developers work.'
  - section 3 `section` role=content text=263 links=3 heading='h2: A stronger framework starts with its people.'
  - section 4 `a` role=content text=11 links=0 → `section-content`
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=q, input[hidden]=category, button[submit]
- list:ul items=10 shape=['a']
- list:ul items=3 shape=[]
- list:ul items=4 shape=[]
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-sponsor-d1.png`

### `page-start-overview` — https://www.djangoproject.com/start/overview/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> cards -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `h1` role=content text=11 links=0
  - section 1 `p` role=content text=250 links=0
  - section 2 `dl` role=cards text=1126 links=4
  - section 3 `div` role=content text=23 links=1
  - section 4 `a` role=content text=11 links=0 → `section-content`
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=q, input[hidden]=category, button[submit]
- list:ul items=10 shape=['a']
- list:ul items=9 shape=['a']
- list:ul items=6 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-start-overview-d1.png`

### `page-weblog` — https://www.djangoproject.com/weblog/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: collection -> navigation -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `ul` role=collection text=2395 links=20 heading='h2: Welcome Our Executive Director'
  - section 1 `div` role=navigation text=17 links=1
  - section 2 `a` role=content text=11 links=0 → `section-content`
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=q, input[hidden]=category, button[submit]
- list:ul items=10 shape=['a']
- list:ul items=10 shape=['h2', 'span', 'p', 'a']
- list:ul items=2 shape=[]
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-weblog-d1.png`

## Components

| id | kind | pages | appears on | grouping | shape |
|---|---|---|---|---|---|
| `nav-primary-1` | navigation | 8 | `page-community`, `page-download`, `page-foundation`, `page-fundraising`, `page-root`, `page-sponsor` | similar | 11 links |
| `nav-footer-2` | footer-navigation | 8 | `page-community`, `page-download`, `page-foundation`, `page-fundraising`, `page-root`, `page-sponsor` | similar | 30 links |
| `section-content` | content | 6 | `page-community`, `page-fundraising`, `page-root`, `page-sponsor`, `page-start-overview`, `page-weblog` | — | i |
| `section-collection` | collection | 2 | `page-foundation`, `page-fundraising` | — | li |

## Design system

- **text_primary**: #0c3c26
- **surface**: #f8f8f8
- **accent**: #20aa76

| colour | uses | pages |
|---|---|---|
| #0c3c26 | 1994 | 8 |
| #20aa76 | 912 | 8 |
| #f1fff7 | 459 | 8 |
| #2b8c67 | 88 | 8 |
| #44b78b | 65 | 8 |
| #0c4b33 | 48 | 8 |
| #ffffff | 38 | 8 |
| #c9f0dd | 24 | 8 |
| #859d94 | 17 | 3 |
| #f8f8f8 | 12 | 8 |
| #000000 | 10 | 8 |
| #93d7b7 | 8 | 8 |

- shared colours (≥ half the pages): #0c3c26, #20aa76, #f1fff7, #2b8c67, #44b78b, #0c4b33, #ffffff, #c9f0dd, #f8f8f8, #000000, #93d7b7
- page-specific colours: 3

| font stack | uses | pages |
|---|---|---|
| Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif | 3457 | 8 |

| role | size | weight | family |
|---|---|---|---|
| body | 18px | 400 | Roboto, Corbel, Avenir, "Lucida Grande", |
| h1 | 32px | 400 | Roboto, Corbel, Avenir, "Lucida Grande", |
| h2 | 24px | 400 | Roboto, Corbel, Avenir, "Lucida Grande", |
| h3 | 20px | 700 | Roboto, Corbel, Avenir, "Lucida Grande", |
| p | 13px | 700 | Roboto, Corbel, Avenir, "Lucida Grande", |
| a | 18px | 400 | Roboto, Corbel, Avenir, "Lucida Grande", |
| button | 20px | 400 | Roboto, Corbel, Avenir, "Lucida Grande", |
| input | 16px | 400 | Roboto, Corbel, Avenir, "Lucida Grande", |
| li | 13px | 700 | Roboto, Corbel, Avenir, "Lucida Grande", |

- radii: 10px×60, 4px×19, 5px×15, 20px×9, 8px×9
- **breakpoints**:  _(unknown: no same-origin stylesheet rules were readable)_
- **dark mode**:  _(unknown: color-scheme preference was not measured; Phase 2 reads rendered styles only)_

## Assets (references only)

- images 12, stylesheets 1, icons 2, font files 0, font families 0
  - `https://media.djangoproject.com/cache/00/84/00841ce334a02ab851766b6d65107bcc.png` alt='ohne-makler' pages=3
  - `https://media.djangoproject.com/cache/42/8f/428f77b37877b0a4e6eb6fed896a6498.jpg` alt='Six Feet Up' pages=3
  - `https://media.djangoproject.com/cache/48/04/48040d049f8f6e4fd6fd6e9be070580e.png` alt='SerpApi' pages=3
  - `https://media.djangoproject.com/cache/71/4b/714b3473ed0cf3665f6b894d3be9491e.png` alt='Kraken Tech' pages=5
  - `https://media.djangoproject.com/cache/7a/f9/7af9c770dc49465739a82c91a0eb3d51.png` alt='Sentry' pages=5
  - `https://media.djangoproject.com/cache/b5/c7/b5c70cf2f2b600e8ab6ba363a3b99914.png` alt='Logo of company pretix' pages=1

## Interactions

- forms 9, candidates 52, controls: aria_controls 0, aria_expanded 0, buttons 25, contenteditable 0, details 0, dialog_like 0
- links: 1247 total, 705 internal, 45 external hosts
- unobserved: no control was activated: clicks, toggles and menus are counted, never exercised
- unobserved: no form was submitted, so validation behaviour and error surfaces are unobserved
- unobserved: client-side state transitions (tabs, modals, accordions) are unobserved
- unobserved: hover, focus and disabled visual states were not measured
- unobserved: sorting, filtering, search and pagination behaviour is unobserved
- unobserved: authenticated and access-controlled areas were not inspected

## Information architecture

- primary navigation: 11 destination(s)
  - Django: `/` -> `page-root`
  - COMMUNITY: `/community/` -> `page-community`
  - DOWNLOAD: `/download/` -> `page-download`
  - FOUNDATION: `/foundation/` -> `page-foundation`
  - ♥ DONATE: `/fundraising/` -> `page-fundraising`
  - SPONSOR: `/sponsor/` -> `page-sponsor`
  - OVERVIEW: `/start/overview/` -> `page-start-overview`
  - NEWS: `/weblog/` -> `page-weblog`
  - ISSUES: `https://code.djangoproject.com/` -> not inspected
  - DOCUMENTATION: `https://docs.djangoproject.com/` -> not inspected
  - CODE: `https://github.com/django/django` -> not inspected
- footer navigation: 30 destination(s)
  - Django: `/` -> `page-root`
  - Join a Group: `/community/` -> `page-community`
  - Code of Conduct: `/conduct/` -> not inspected
  - Diversity Statement: `/diversity/` -> not inspected
  - Django Software Foundation: `/foundation/` -> `page-foundation`
  - Corporate membership: `/foundation/corporate-members/` -> not inspected
  - Benevity Workplace Giving Program: `/foundation/donate/` -> not inspected
  - Individual membership: `/foundation/individual-members/` -> not inspected
  - Team Organization: `/foundation/teams/` -> not inspected
  - Donate to Django: `/fundraising/` -> `page-fundraising`
  - In-kind donors: `/fundraising/` -> `page-fundraising`
  - News RSS: `/rss/weblog/` -> not inspected
- page parents: `page-community` (top level), `page-download` (top level), `page-foundation` (top level), `page-fundraising` (top level), `page-root` (top level), `page-sponsor` (top level), `page-start-overview` (top level), `page-weblog` (top level)

## Cross-page analysis

- thresholds: {"max_components": 40, "max_conflicts": 25, "nav_similarity": 0.8, "shared_token_ratio": 0.5}
- navigation regions shared across pages: 2
  - navigation on 8 page(s) (11 links, similar, similarity 0.909)
  - footer-navigation on 8 page(s) (30 links, similar, similarity 0.935)
- navigation regions on a single page: 0
- near-duplicate page groups: 0
- conflicting observations: 10
  - asset:https://media.djangoproject.com/cache/00/84/00841ce334a02ab851766b6d65107bcc.png resolved by: first observation by page id is kept; every value is recorded here
  - asset:https://media.djangoproject.com/cache/42/8f/428f77b37877b0a4e6eb6fed896a6498.jpg resolved by: first observation by page id is kept; every value is recorded here
  - asset:https://media.djangoproject.com/cache/48/04/48040d049f8f6e4fd6fd6e9be070580e.png resolved by: first observation by page id is kept; every value is recorded here
  - asset:https://media.djangoproject.com/cache/71/4b/714b3473ed0cf3665f6b894d3be9491e.png resolved by: first observation by page id is kept; every value is recorded here
  - asset:https://media.djangoproject.com/cache/7a/f9/7af9c770dc49465739a82c91a0eb3d51.png resolved by: first observation by page id is kept; every value is recorded here

## Gaps (first 25)

- [cross_origin] `https://docs.djangoproject.com/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://github.com/django/django` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://code.djangoproject.com/` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.djangoproject.com/start/` — not inspected: the page budget was reached
- [cross_origin] `https://forum.djangoproject.com/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://chat.djangoproject.com/` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.djangoproject.com/weblog/2026/dec/01/welcome-our-executive-director/` — not inspected: the page budget was reached
- [page_limit] `https://www.djangoproject.com/weblog/2026/nov/15/2027-dsf-board-nominations/` — not inspected: the page budget was reached
- [page_limit] `https://www.djangoproject.com/weblog/2026/nov/20/dsf-member-of-the-month-johannes-maron/` — not inspected: the page budget was reached
- [cross_origin] `https://docs.djangoproject.com/en/stable/intro/install/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://docs.djangoproject.com/en/stable/intro/tutorial01/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://docs.djangoproject.com/en/stable/topics/db/models/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://docs.djangoproject.com/en/stable/intro/tutorial02/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://docs.djangoproject.com/en/stable/topics/templates/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://docs.djangoproject.com/en/stable/topics/i18n/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://dashboard.djangoproject.com/` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.djangoproject.com/contact/foundation/` — not inspected: the page budget was reached
- [cross_origin] `https://docs.djangoproject.com/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://github.com/django/django` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://code.djangoproject.com/` — outside the inspected origin; recorded but never fetched
- [depth] `https://www.djangoproject.com/start/` — not inspected: beyond the configured crawl depth
- [cross_origin] `https://docs.djangoproject.com/en/stable/intro/overview/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://docs.djangoproject.com/en/stable/topics/security/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://docs.djangoproject.com/en/stable/faq/general/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://disqus.com/` — outside the inspected origin; recorded but never fetched

## Validation

- result: valid

| severity | code | path | message |
|---|---|---|---|
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[11].target` | internal target '/rss/weblog/' is neither a page nor recorded in gaps |
| warning | coverage.limited | `$.limits.limits_hit` | the inspection stopped at its limits: pages |

## Artifacts

- inspection: `C:\Users\Lenovo\tutorial\Python\Python_app\AIagent\b24_audit\corporate_django\inspection\inspection.json`
- specification: `website_spec.json`
- validation: `validation.json`
- summary: `website_spec.md`

