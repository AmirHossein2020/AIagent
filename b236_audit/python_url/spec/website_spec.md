# Website specification: Welcome to Python.org

- source: `https://www.python.org/`
- entry: `https://www.python.org/`  ·  origin: `https://www.python.org`
- reconstruction id: `rec-f592cc4ea61d`  ·  spec_version: 1.0
- built from inspection: `C:\Users\Lenovo\tutorial\Python\Python_app\AIagent\b236_audit\python_url\inspection\inspection.json`
- inspected: 2026-12-01T11:55:50+00:00 → 2026-12-01T11:56:44+00:00 (53.97 s)
- pages: 8  ·  components: 8  ·  facts: 33 observed / 158 inferred / 10 unknown  ·  evidence per observed claim: 1.0
- validation: valid, 7 warning(s)

## Identity

- **title**: Welcome to Python.org
- **purpose**: content_site _(inferred, confidence 0.4)_ — 6 of 8 pages classified as content by structural signals
- **audience**:  _(unknown: no semantic model in Phase 3; audience inference belongs to Phase 4's analyst)_
- **language**: en

## Coverage and limitations
- pages inspected 8, failed 0, skipped 168, blocked requests 0
- limits: pages<=8, depth<=1, deadline 180.0 s  ·  hits: pages
- gaps by reason: absent×16, cross_origin×54, depth×101, page_limit×13

## Page inventory

| id | depth | route | title | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-root` | 0 | `/` | Welcome to Python.org | — | 5 | 1 | 7 |
| `page-about` | 1 | `/about/` | About Python™ \| Python.org | page-root | 5 | 1 | 6 |
| `page-accounts-login` | 1 | `/accounts/login/` | Sign In to Python.org | page-root | 5 | 2 | 7 |
| `page-accounts-signup` | 1 | `/accounts/signup/` | Signup for Python.org | page-root | 5 | 2 | 7 |
| `page-community` | 1 | `/community/` | Our Community \| Python.org | page-root | 5 | 1 | 8 |
| `page-community-irc` | 1 | `/community/irc/` | Internet Relay Chat \| Python.org | page-root | 5 | 1 | 7 |
| `page-jobs` | 1 | `/jobs/` | Python Job Board \| Python.org | page-root | 5 | 1 | 4 |
| `page-psf-landing` | 1 | `/psf-landing/` | Python Software Foundation | page-root | 5 | 1 | 4 |

### `page-root` — https://www.python.org/

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: content -> content -> header -> content -> footer _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 0  ·  status 200  ·  parent —
  - section 0 `div` role=content text=165 links=0 → `section-content`
  - section 1 `div` role=content text=51 links=9 → `section-content`
  - section 2 `header` role=header text=662 links=93 → `section-header-h4-python-is-a-programming-language-that` heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.'
  - section 3 `div` role=content text=2120 links=54 heading='h2: Get Started'
  - section 4 `footer` role=footer text=1015 links=74 → `section-footer`
- form `GET https://www.python.org/search/` (2 controls): input[search]=q, button[submit]=submit
- table rows=1 columns=[]
- list:ul items=6 shape=['a']
- list:ul items=1 shape=['a', 'ul']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-d0.png`

### `page-about` — https://www.python.org/about/

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: content -> content -> header -> content -> footer _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=165 links=0 → `section-content`
  - section 1 `div` role=content text=51 links=9 → `section-content`
  - section 2 `header` role=header text=303 links=74 heading='h1: Python is powerful... and fast; plays well with others; runs everywhere; is friendly & easy to learn; is Open.'
  - section 3 `div` role=content text=2226 links=37 → `section-content-h2-getting-started` heading='h2: Getting Started'
  - section 4 `footer` role=footer text=1015 links=74 → `section-footer`
- form `GET https://www.python.org/search/` (2 controls): input[search]=q, button[submit]=submit
- list:ul items=6 shape=['a']
- list:ul items=1 shape=['a', 'ul']
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-about-d1.png`

### `page-accounts-login` — https://www.python.org/accounts/login/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> header -> content -> footer _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=165 links=0 → `section-content`
  - section 1 `div` role=content text=51 links=9 → `section-content`
  - section 2 `header` role=header text=104 links=86 → `section-header-h4-python-is-a-programming-language-that` heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.'
  - section 3 `div` role=content text=149 links=3 heading='h1: Sign In'
  - section 4 `footer` role=footer text=1015 links=74 → `section-footer`
- form `GET https://www.python.org/search/` (2 controls): input[search]=q, button[submit]=submit
- form `POST https://www.python.org/accounts/login/` (5 controls): input[hidden]=csrfmiddlewaretoken, input[text]=login*, input[password]=password*, input[checkbox]=remember, button[submit]
- list:ul items=6 shape=['a']
- list:ul items=1 shape=['a', 'ul']
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-accounts-login-d1.png`

### `page-accounts-signup` — https://www.python.org/accounts/signup/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> header -> content -> footer _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=165 links=0 → `section-content`
  - section 1 `div` role=content text=51 links=9 → `section-content`
  - section 2 `header` role=header text=104 links=86 → `section-header-h4-python-is-a-programming-language-that` heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.'
  - section 3 `div` role=content text=262 links=2 heading='h1: Sign Up'
  - section 4 `footer` role=footer text=1015 links=74 → `section-footer`
- form `GET https://www.python.org/search/` (2 controls): input[search]=q, button[submit]=submit
- form `POST https://www.python.org/accounts/signup/` (7 controls): input[hidden]=csrfmiddlewaretoken, input[email]=email*, input[text]=username*, input[password]=password1*, input[password]=password2*, input[text]=email_body_text, button[submit]
- list:ul items=6 shape=['a']
- list:ul items=1 shape=['a', 'ul']
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-accounts-signup-d1.png`

### `page-community` — https://www.python.org/community/

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: content -> content -> header -> content -> footer _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=165 links=0 → `section-content`
  - section 1 `div` role=content text=51 links=9 → `section-content`
  - section 2 `header` role=header text=452 links=89 → `section-header-h4-python-is-a-programming-language-that` heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.'
  - section 3 `div` role=content text=1574 links=13 → `section-content-h2-getting-started` heading='h2: Getting Started'
  - section 4 `footer` role=footer text=1015 links=74 → `section-footer`
- form `GET https://www.python.org/search/` (2 controls): input[search]=q, button[submit]=submit
- list:ul items=6 shape=['a']
- list:ul items=1 shape=['a', 'ul']
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-community-d1.png`

### `page-community-irc` — https://www.python.org/community/irc/

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: content -> content -> header -> content -> footer _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=165 links=0 → `section-content`
  - section 1 `div` role=content text=51 links=9 → `section-content`
  - section 2 `header` role=header text=104 links=86 → `section-header-h4-python-is-a-programming-language-that` heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.'
  - section 3 `div` role=content text=1549 links=4 heading='h1: Internet Relay Chat'
  - section 4 `footer` role=footer text=1015 links=74 → `section-footer`
- form `GET https://www.python.org/search/` (2 controls): input[search]=q, button[submit]=submit
- list:ul items=6 shape=['a']
- list:ul items=1 shape=['a', 'ul']
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-community-irc-d1.png`

### `page-jobs` — https://www.python.org/jobs/

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: content -> content -> header -> content -> footer _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=165 links=0 → `section-content`
  - section 1 `div` role=content text=51 links=9 → `section-content`
  - section 2 `header` role=header text=130 links=53 heading='h2: Get exploring!'
  - section 3 `div` role=content text=3869 links=123 heading='h2: NEW Software Developer Intern (Python / Full-Stack) Nestack Technologies Pvt Ltd Hyderabad, Telangana, India'
  - section 4 `footer` role=footer text=1015 links=74 → `section-footer`
- form `GET https://www.python.org/search/` (2 controls): input[search]=q, button[submit]=submit
- list:ul items=6 shape=['a']
- list:ul items=1 shape=['a', 'ul']
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-jobs-d1.png`

### `page-psf-landing` — https://www.python.org/psf-landing/

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: content -> content -> header -> content -> footer _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=165 links=0 → `section-content`
  - section 1 `div` role=content text=51 links=9 → `section-content`
  - section 2 `header` role=header text=237 links=56 heading='h1: The Python Software Foundation is the charitable organization behind the Python programming language.'
  - section 3 `div` role=content text=1849 links=20 heading='h1: We support the Python Community through...'
  - section 4 `footer` role=footer text=1015 links=74 → `section-footer`
- form `GET https://www.python.org/search/` (2 controls): input[search]=q, button[submit]=submit
- list:ul items=6 shape=['a']
- list:ul items=1 shape=['a', 'ul']
- list:ul items=3 shape=['a']
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-psf-d1.png`

## Components

| id | kind | pages | appears on | grouping | shape |
|---|---|---|---|---|---|
| `nav-primary-1` | navigation | 8 | `page-about`, `page-accounts-login`, `page-accounts-signup`, `page-community`, `page-community-irc`, `page-jobs` | identical | 9 links |
| `nav-footer-2` | footer-navigation | 8 | `page-about`, `page-accounts-login`, `page-accounts-signup`, `page-community`, `page-community-irc`, `page-jobs` | identical | 30 links |
| `nav-primary-3` | navigation | 6 | `page-about`, `page-accounts-login`, `page-accounts-signup`, `page-community`, `page-community-irc`, `page-root` | similar | 30 links |
| `nav-primary-4` | navigation | 5 | `page-accounts-login`, `page-accounts-signup`, `page-community`, `page-community-irc`, `page-root` | identical | 30 links |
| `section-content` | content | 8 | `page-about`, `page-accounts-login`, `page-accounts-signup`, `page-community`, `page-community-irc`, `page-jobs` | — | nav |
| `section-footer` | footer | 8 | `page-about`, `page-accounts-login`, `page-accounts-signup`, `page-community`, `page-community-irc`, `page-jobs` | — | div |
| `section-header-h4-python-is-a-programming-language-that` | header | 5 | `page-accounts-login`, `page-accounts-signup`, `page-community`, `page-community-irc`, `page-root` | — | div |
| `section-content-h2-getting-started` | content | 2 | `page-about`, `page-community` | — | div |

## Design system

- **text_primary**: #444444
- **surface**: #ffffff
- **accent**: #999999

| colour | uses | pages |
|---|---|---|
| #666666 | 1214 | 8 |
| #444444 | 854 | 8 |
| rgba(51, 51, 51, 0.90) | 378 | 8 |
| #3776ab | 296 | 8 |
| #bbbbbb | 248 | 8 |
| #e6e8ea | 114 | 8 |
| #999999 | 107 | 8 |
| #555555 | 64 | 8 |
| #4d4d4d | 47 | 6 |
| #cccccc | 32 | 5 |
| #ffd343 | 26 | 2 |
| #d6e5f2 | 24 | 4 |

- shared colours (≥ half the pages): #666666, #444444, rgba(51, 51, 51, 0.90), #3776ab, #bbbbbb, #e6e8ea, #999999, #555555, #4d4d4d, #cccccc, #d6e5f2, #ffffff
- page-specific colours: 7

| font stack | uses | pages |
|---|---|---|
| SourceSansProRegular, Arial, sans-serif | 3222 | 8 |
| Flux-Bold, SourceSansProBold, Arial, sans-serif | 101 | 8 |
| Flux-Regular, SourceSansProRegular, Arial, sans-serif | 96 | 8 |
| SourceSansProBold, Arial, sans-serif | 48 | 8 |
| Georgia, serif | 1 | 1 |

| role | size | weight | family |
|---|---|---|---|
| body | 16px | 400 | SourceSansProRegular, Arial, sans-serif |
| h1 | 27.6px | 400 | SourceSansProBold, Arial, sans-serif |
| h2 | 24.1501px | 400 | Flux-Regular, SourceSansProRegular, Aria |
| h3 | 20.6719px | 400 | SourceSansProRegular, Arial, sans-serif |
| p | 16px | 700 | SourceSansProRegular, Arial, sans-serif |
| a | 16px | 400 | SourceSansProRegular, Arial, sans-serif |
| button | 16px | 400 | SourceSansProRegular, Arial, sans-serif |
| input | 16px | 400 | SourceSansProRegular, Arial, sans-serif |
| li | 16px | 400 | SourceSansProRegular, Arial, sans-serif |

- radii: 6px×85, 8px×8
- **breakpoints**: ["(max-width: 24.9375em)", "(max-width: 30em)", "(min-width: 25em)", "(min-width: 30em)", "(min-width: 32.5em)", "(min-width: 39.9375em) and (max-width: 58.75em)", "(min-width: 40em)", "(min-width: 50em)", "(min-width: 58.75em)", "(min-width: 64em)", "(min-width: 75em)"] — media conditions read from CSSOM; layout thresholds are not inferred from them
- **dark mode**:  _(unknown: color-scheme preference was not measured; Phase 2 reads rendered styles only)_

## Assets (references only)

- images 13, stylesheets 4, icons 2, font files 0, font families 1
  - `https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/cache/02/e2/02e2b3fe6073ea810225a8db6f1f3bcd.png` alt='Meta logo' pages=1
  - `https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/cache/42/75/4275784f1c08ffcf3bcd80737457a280.png` alt='Microsoft logo' pages=1
  - `https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/cache/48/08/48086cc37509aa28be13f56c4e8558db.png` alt='Bloomberg logo' pages=1
  - `https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/cache/74/ff/74ff72de3d8cc1934906cf58f2ebde8e.png` alt='NVIDIA logo' pages=1
  - `https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/cache/8e/ee/8eee5260675b555385971a4860bf6475.png` alt='Sentry logo' pages=1
  - `https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/cache/96/d5/96d5cd66c0285175d12167c203937f35.png` alt='Google logo' pages=1

## Interactions

- forms 10, candidates 50, controls: aria_controls 0, aria_expanded 0, buttons 10, contenteditable 0, details 0, dialog_like 0
- links: 1543 total, 1156 internal, 16 external hosts
- unobserved: no control was activated: clicks, toggles and menus are counted, never exercised
- unobserved: no form was submitted, so validation behaviour and error surfaces are unobserved
- unobserved: client-side state transitions (tabs, modals, accordions) are unobserved
- unobserved: hover, focus and disabled visual states were not measured
- unobserved: sorting, filtering, search and pagination behaviour is unobserved
- unobserved: authenticated and access-controlled areas were not inspected

## Information architecture

- primary navigation: 6 destination(s)
  - Python: `/` -> `page-root`
  - Community: `/community/` -> `page-community`
  - Jobs: `/jobs/` -> `page-jobs`
  - PSF: `/psf/` -> not inspected
  - Docs: `https://docs.python.org/` -> not inspected
  - PyPI: `https://pypi.org/` -> not inspected
- footer navigation: 29 destination(s)
  - About: `/about/` -> `page-about`
  - Applications: `/about/apps/` -> not inspected
  - Getting Started: `/about/gettingstarted/` -> not inspected
  - Help: `/about/help/` -> not inspected
  - Quotes: `/about/quotes/` -> not inspected
  - Community: `/community/` -> `page-community`
  - Diversity: `/community/diversity/` -> not inspected
  - Forums: `/community/forums/` -> not inspected
  - IRC: `/community/irc/` -> `page-community-irc`
  - Mailing Lists: `/community/lists/` -> not inspected
  - Docs: `/doc/` -> not inspected
  - Documentation: `/doc/` -> not inspected
- page parents: `page-about` (top level), `page-accounts-login` (top level), `page-accounts-signup` (top level), `page-community` (top level), `page-community-irc` (top level), `page-jobs` (top level), `page-psf-landing` (top level), `page-root` (top level)

## Cross-page analysis

- thresholds: {"max_components": 40, "max_conflicts": 25, "nav_similarity": 0.8, "shared_token_ratio": 0.5}
- navigation regions shared across pages: 4
  - footer-navigation on 8 page(s) (30 links, identical, similarity 1.0)
  - navigation on 8 page(s) (9 links, identical, similarity 1.0)
  - navigation on 5 page(s) (30 links, identical, similarity 1.0)
  - navigation on 6 page(s) (30 links, similar, similarity 0.812)
- navigation regions on a single page: 6
- near-duplicate page groups: 0
- conflicting observations: 0

## Gaps (first 25)

- [cross_origin] `https://docs.python.org/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://pypi.org/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://donate.python.org/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://www.linkedin.com/company/python-software-foundation/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://fosstodon.org/@ThePSF` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://twitter.com/ThePSF` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.python.org/about/apps/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/about/quotes/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/about/gettingstarted/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/about/help/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/about` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/downloads/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/downloads/source/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/downloads/windows/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/downloads/macos/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/downloads/android/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/downloads/ios/` — not inspected: the page budget was reached
- [page_limit] `https://www.python.org/download/other/` — not inspected: the page budget was reached
- [cross_origin] `https://docs.python.org/3/license.html` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.python.org/download/alternatives` — not inspected: the page budget was reached
- [depth] `https://www.python.org/psf-landing/` — not inspected: beyond the configured crawl depth
- [depth] `https://www.python.org/psf-landing/` — not inspected: beyond the configured crawl depth
- [cross_origin] `https://docs.python.org/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://pypi.org/` — outside the inspected origin; recorded but never fetched
- [depth] `https://www.python.org/psf-landing/` — not inspected: beyond the configured crawl depth

## Validation

- result: valid

| severity | code | path | message |
|---|---|---|---|
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[12].target` | internal target '/doc/av' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[13].target` | internal target '/doc/essays/' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[6].target` | internal target '/community/diversity/' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[7].target` | internal target '/community/forums/' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[9].target` | internal target '/community/lists/' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.primary_nav[3].target` | internal target '/psf/' is neither a page nor recorded in gaps |
| warning | coverage.limited | `$.limits.limits_hit` | the inspection stopped at its limits: pages |

## Artifacts

- inspection: `C:\Users\Lenovo\tutorial\Python\Python_app\AIagent\b236_audit\python_url\inspection\inspection.json`
- specification: `website_spec.json`
- validation: `validation.json`
- summary: `website_spec.md`

