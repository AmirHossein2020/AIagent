# Website specification: Internet for people, not profit — Mozilla Global

- source: `https://www.mozilla.org/`
- entry: `https://www.mozilla.org/`  ·  origin: `https://www.mozilla.org`
- reconstruction id: `rec-bb152785d5b3`  ·  spec_version: 1.0
- built from inspection: `f22_audit/mozilla.org/inspection.json`
- inspected: 2026-11-15T19:04:22+00:00 → 2026-11-15T19:04:53+00:00 (31.28 s)
- pages: 4  ·  components: 2  ·  facts: 22 observed / 137 inferred / 3 unknown  ·  evidence per observed claim: 1.0
- validation: valid, 4 warning(s)

## Identity

- **title**: Internet for people, not profit — Mozilla Global
- **purpose**: form_site _(inferred, confidence 0.4)_ — 3 of 4 pages classified as form by structural signals
- **audience**:  _(unknown: no semantic model in Phase 3; audience inference belongs to Phase 4's analyst)_
- **language**: en

## Coverage and limitations
- pages inspected 4, failed 0, skipped 130, blocked requests 0
- limits: pages<=4, depth<=1, deadline 150.0 s  ·  hits: pages
- gaps by reason: absent×1, cross_origin×84, depth×24, page_limit×22

## Page inventory

| id | depth | route | title | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-root` | 0 | `/` | Internet for people, not profit —… | — | 2 | 0 | 2 |
| `page-en-us` | 1 | `/en-US/` | Mozilla - Internet for people, not… | — | 9 | 2 | 2 |
| `page-en-us-privacy-websites-cookie-settings` | 1 | `/en-US/privacy/websites/cookie-settings/` | Cookie settings — Mozilla | page-en-us | 3 | 2 | 2 |
| `page-en-us-products` | 1 | `/en-US/products/` | Mozilla’s products — Mozilla (US) —… | page-en-us | 3 | 2 | 2 |

### `page-root` — https://www.mozilla.org/

- **purpose**: listing _(inferred, confidence 0.45)_ — a list of five or more linked items
- **layout**: header -> collection _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 0  ·  status 200  ·  parent —
  - section 0 `header` role=header text=96 links=0 heading='h1: Choose your language or locale to browse Mozilla.org'
  - section 1 `section` role=collection text=799 links=80
- list:ul items=2 shape=['a', 'div']
- list:ul items=9 shape=['section']
- list:ul items=4 shape=['section']
- screenshot: `f22_audit/mozilla.org/www.mozilla.org-d0.png`

### `page-en-us` — https://www.mozilla.org/en-US/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> content -> content -> content -> content -> content -> collection -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent —
  - section 0 `div` role=content text=143 links=1 heading='h1: Welcome to Mozilla'
  - section 1 `div` role=content text=0 links=0
  - section 2 `div` role=content text=748 links=8 heading='h2: Love the internet again'
  - section 3 `div` role=content text=390 links=1 heading='h2: Build A Better Future'
  - section 4 `div` role=content text=0 links=0
  - section 5 `section` role=content text=241 links=2 heading='h2: Explore issues shaping the technology landscape'
  - section 6 `section` role=content text=221 links=1 heading='h2: State of Mozilla'
  - section 7 `section` role=collection text=1096 links=6 heading='h2: AI for the people'
- form `POST https://abdri3ttkb.execute-api.us-east-2.amazonaws.com/api/newsletter/mozillaorg` (7 controls): input[checkbox]=newsletters, input[hidden]=source_url, input[email]=email*, select[select-one]=country*, select[select-one]=lang*, input[checkbox]=privacy*, button[submit]
- form `GET https://www.mozilla.org/en-US/#` (1 controls): select[select-one]=lang
- list:ul items=2 shape=['a', 'div']
- list:ul items=9 shape=['section']
- list:ul items=4 shape=['section']
- screenshot: `f22_audit/mozilla.org/www.mozilla.org-en-US-d1.png`

### `page-en-us-privacy-websites-cookie-settings` — https://www.mozilla.org/en-US/privacy/websites/cookie-settings/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: header -> form -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-en-us
  - section 0 `header` role=header text=579 links=0 heading='h1: Cookie settings'
  - section 1 `form` role=form text=295 links=0 heading='h2: How Mozilla uses Cookies'
  - section 2 `section` role=content text=204 links=1 heading='h2: Our privacy notice'
- form `GET https://www.mozilla.org/en-US/privacy/websites/cookie-settings/` (5 controls): input[radio]=cookie-radio-preference, input[radio]=cookie-radio-preference, input[radio]=cookie-radio-analytics, input[radio]=cookie-radio-analytics, button[submit]
- form `GET https://www.mozilla.org/en-US/privacy/websites/cookie-settings/#` (1 controls): select[select-one]=lang
- list:ul items=2 shape=['a', 'div']
- list:ul items=9 shape=['section']
- list:ul items=4 shape=['section']
- screenshot: `f22_audit/mozilla.org/www.mozilla.org-en-US-privacy-websites-c-d1.png`

### `page-en-us-products` — https://www.mozilla.org/en-US/products/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: header -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-en-us
  - section 0 `header` role=header text=123 links=0 heading='h1: Products'
  - section 1 `div` role=content text=1315 links=16 heading='h2: For everyone'
  - section 2 `div` role=content text=226 links=4 heading='h2: One login. Everything Mozilla.'
- form `GET ref: <Node>` (11 controls): input[hidden]=action, input[hidden]=entrypoint, input[hidden]=form_type, input[hidden]=flow_id, input[hidden]=flow_begin_time, input[hidden]=device_id, input[hidden]=utm_source, input[hidden]=utm_medium
- form `GET https://www.mozilla.org/en-US/products/#` (1 controls): select[select-one]=lang
- list:ul items=2 shape=['a', 'div']
- list:ul items=9 shape=['section']
- list:ul items=4 shape=['section']
- screenshot: `f22_audit/mozilla.org/www.mozilla.org-en-US-products-d1.png`

## Components

| id | kind | pages | appears on | grouping | shape |
|---|---|---|---|---|---|
| `nav-primary-1` | navigation | 4 | `page-en-us`, `page-en-us-privacy-websites-cookie-settings`, `page-en-us-products`, `page-root` | identical | 23 links |
| `nav-footer-2` | footer-navigation | 4 | `page-en-us`, `page-en-us-privacy-websites-cookie-settings`, `page-en-us-products`, `page-root` | similar | 30 links |

## Design system

- **text_primary**: #000000
- **surface**: #ffffff
- **accent**: #000000

| colour | uses | pages |
|---|---|---|
| #000000 | 951 | 4 |
| #ffffff | 423 | 4 |
| #161616 | 18 | 4 |
| #0060df | 13 | 1 |
| #b3b3b3 | 12 | 4 |
| #fafafa | 10 | 3 |
| #6d6d6d | 8 | 4 |
| #414141 | 3 | 1 |
| #d70022 | 1 | 1 |
| #faf0e6 | 1 | 1 |
| #fff1f8 | 1 | 1 |

- shared colours (≥ half the pages): #000000, #ffffff, #161616, #b3b3b3, #fafafa, #6d6d6d
- page-specific colours: 5

| font stack | uses | pages |
|---|---|---|
| "Mozilla Text", "Helvetica Neue", Arial, X-LocaleSpecific, sans-serif | 1281 | 4 |
| "Mozilla Headline", "Helvetica Neue", Arial, X-LocaleSpecific, sans-serif | 74 | 4 |

| role | size | weight | family |
|---|---|---|---|
| body | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |
| h1 | 56px | 600 | "Mozilla Headline", "Helvetica Neue", Ar |
| h2 | 24px | 600 | "Mozilla Headline", "Helvetica Neue", Ar |
| h3 | 28px | 600 | "Mozilla Headline", "Helvetica Neue", Ar |
| p | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |
| a | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |
| button | 16px | 700 | "Mozilla Text", "Helvetica Neue", Arial, |
| input | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |
| li | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |

- radii: 4px×10, 16px×5, 50%×4
- **breakpoints**: ["(forced-colors)", "(max-width: 400px)", "(max-width: 400px) and (min-width: 768px)", "(max-width: 768px)", "(max-width: 768px) and (prefers-reduced-motion: reduce)", "(min-height: 600px)", "(min-height: 600px) and (min-width: 1024px)", "(min-height: 600px) and (min-width: 768px)", "(min-height: 600px) and (prefers-reduced-motion: reduce)", "(min-width: 1015px)", "(min-width: 1024px)", "(min-width: 1024px) and (prefers-reduced-motion: no-preference)", "(min-width: 1312px)", "(min-width: 1440px)", "(min-width: 320px)", "(min-width: 480px)", "(min-width: 768px)", "(prefers-reduced-motion: reduce)", "only screen and (-webkit-min-device-pixel-ratio: 1.5), only screen and (min-resolution: 1.5dppx), only screen and (min-resolution: 144dpi)", "screen and (max-width: 1023px)"] — media conditions read from CSSOM; layout thresholds are not inferred from them
- **dark mode**:  _(unknown: color-scheme preference was not measured; Phase 2 reads rendered styles only)_

## Assets (references only)

- images 14, stylesheets 10, icons 3, font files 0, font families 4
  - `https://www.mozilla.org/media/cms/images/MOZstill051_iRGo1AU.2e16d0ba.fill-400x200.jpg` alt='A woman holding her hand out and watching a butterfly spread its wings' pages=1
  - `https://www.mozilla.org/media/cms/images/download_1.39e371cc.fill-400x200.png` alt='State of Open Source AI' pages=1
  - `https://www.mozilla.org/media/img/l10n/en-US/firefox/android/btn-google-play.77bdbc935c58.png` alt='Get it on Google Play' pages=1
  - `https://www.mozilla.org/media/img/logos/0din/logo-0din.50589c5926d2.svg` alt='' pages=4
  - `https://www.mozilla.org/media/img/logos/m24/lockup-black.f2ddba3f0724.svg` alt='Mozilla' pages=4
  - `https://www.mozilla.org/media/img/logos/m24/wordmark-white.2d673bb5b33a.svg` alt='' pages=2

## Interactions

- forms 6, candidates 55, controls: aria_controls 22, aria_expanded 8, buttons 24, contenteditable 0, details 6, dialog_like 0
- links: 351 total, 181 internal, 12 external hosts
- unobserved: no control was activated: clicks, toggles and menus are counted, never exercised
- unobserved: no form was submitted, so validation behaviour and error surfaces are unobserved
- unobserved: client-side state transitions (tabs, modals, accordions) are unobserved
- unobserved: hover, focus and disabled visual states were not measured
- unobserved: sorting, filtering, search and pagination behaviour is unobserved
- unobserved: authenticated and access-controlled areas were not inspected

## Information architecture

- primary navigation: 23 destination(s)
  - (unlabelled): `/en-US/` -> `page-en-us`
  - About Mozilla: `/en-US/about/` -> not inspected
  - About us: `/en-US/about/` -> not inspected
  - The Mozilla Manifesto: `/en-US/about/manifesto/` -> not inspected
  - Mozilla Advertising: `/en-US/advertising/` -> not inspected
  - Get Involved: `/en-US/contribute/` -> not inspected
  - All products: `/en-US/products/` -> `page-en-us-products`
  - Products: `/en-US/products/` -> `page-en-us-products`
  - Mozilla Monitor: `/en-US/products/monitor/` -> not inspected
  - Mozilla VPN: `/en-US/products/vpn/` -> not inspected
  - 0DIN: `https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` -> not inspected
  - Blog: `https://blog.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` -> not inspected
- footer navigation: 30 destination(s)
  - Leadership: `/en-US/about/leadership/` -> not inspected
  - Legal: `/en-US/about/legal/` -> not inspected
  - Careers: `/en-US/careers/` -> not inspected
  - Contact: `/en-US/contact/` -> not inspected
  - Creative Commons license: `/en-US/foundation/licensing/website-content/` -> not inspected
  - Website Privacy Notice: `/en-US/privacy/websites/` -> not inspected
  - Cookies: `/en-US/privacy/websites/cookie-settings/` -> `page-en-us-privacy-websites-cookie-settings`
  - Security: `/en-US/security/` -> not inspected
  - All languages: `/locales/` -> not inspected
  - Press Center: `https://blog.mozilla.org/category/mozilla/news/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=company` -> not inspected
  - Bluesky (@firefox.com): `https://bsky.app/profile/firefox.com` -> not inspected
  - Bluesky (@mozilla.org): `https://bsky.app/profile/mozilla.org` -> not inspected
- page parents: `page-en-us` (top level), `page-en-us-privacy-websites-cookie-settings` (top level), `page-en-us-products` (top level), `page-root` (top level)

## Cross-page analysis

- thresholds: {"max_components": 40, "max_conflicts": 25, "nav_similarity": 0.8, "shared_token_ratio": 0.5}
- navigation regions shared across pages: 2
  - navigation on 4 page(s) (23 links, identical, similarity 1.0)
  - footer-navigation on 4 page(s) (30 links, similar, similarity 0.935)
- navigation regions on a single page: 2
- near-duplicate page groups: 0
- conflicting observations: 0

## Gaps (first 25)

- [cross_origin] `https://www.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.mozilla.org/en-US/products/vpn/` — not inspected: the page budget was reached
- [page_limit] `https://www.mozilla.org/en-US/products/monitor/` — not inspected: the page budget was reached
- [cross_origin] `https://relay.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://developer.mozilla.org/plus?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://www.thunderbird.net/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://tabstack.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://otari.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.mozilla.org/en-US/about/` — not inspected: the page budget was reached
- [page_limit] `https://www.mozilla.org/en-US/about/manifesto/` — not inspected: the page budget was reached
- [page_limit] `https://www.mozilla.org/en-US/contribute/` — not inspected: the page budget was reached
- [cross_origin] `https://blog.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://www.mozillafoundation.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://www.mozilla.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://mozilla.vc/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.mozilla.org/en-US/advertising/` — not inspected: the page budget was reached
- [cross_origin] `https://builders.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://newproducts.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://www.mozilla.org/ach/` — not inspected: the page budget was reached
- [page_limit] `https://www.mozilla.org/ar/` — not inspected: the page budget was reached
- [page_limit] `https://www.mozilla.org/ast/` — not inspected: the page budget was reached
- [page_limit] `https://www.mozilla.org/be/` — not inspected: the page budget was reached
- [page_limit] `https://www.mozilla.org/bg/` — not inspected: the page budget was reached
- [page_limit] `https://www.mozilla.org/br/` — not inspected: the page budget was reached

## Validation

- result: valid

| severity | code | path | message |
|---|---|---|---|
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[1].target` | internal target '/en-US/about/legal/' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[4].target` | internal target '/en-US/foundation/licensing/website-content/' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[8].target` | internal target '/locales/' is neither a page nor recorded in gaps |
| warning | coverage.limited | `$.limits.limits_hit` | the inspection stopped at its limits: pages |

## Artifacts

- inspection: `f22_audit\mozilla.org\inspection.json`
- specification: `website_spec.json`
- validation: `validation.json`
- summary: `website_spec.md`

