# Website specification: Mozilla - Internet for people, not profit (US)

- source: `https://www.mozilla.org/en-US/`
- entry: `https://www.mozilla.org/en-US/`  ·  origin: `https://www.mozilla.org`
- reconstruction id: `rec-0d801d743799`  ·  spec_version: 1.0
- built from inspection: `f22_audit/live_mozilla/inspection/inspection.json`
- inspected: 2026-11-15T19:39:56+00:00 → 2026-11-15T19:40:14+00:00 (17.28 s)
- pages: 2  ·  components: 2  ·  facts: 15 observed / 76 inferred / 2 unknown  ·  evidence per observed claim: 1.0
- validation: valid, 4 warning(s)

## Identity

- **title**: Mozilla - Internet for people, not profit (US)
- **purpose**: form_site _(inferred, confidence 0.4)_ — 2 of 2 pages classified as form by structural signals
- **audience**:  _(unknown: no semantic model in Phase 3; audience inference belongs to Phase 4's analyst)_
- **language**: en

## Coverage and limitations
- pages inspected 2, failed 0, skipped 67, blocked requests 0
- limits: pages<=2, depth<=1, deadline 100.0 s  ·  hits: pages
- gaps by reason: cross_origin×48, depth×12, page_limit×7

## Page inventory

| id | depth | route | title | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-en-us` | 0 | `/en-US/` | Mozilla - Internet for people, not… | — | 9 | 2 | 2 |
| `page-en-us-privacy-websites-cookie-settings` | 1 | `/en-US/privacy/websites/cookie-settings/` | Cookie settings — Mozilla | page-en-us | 3 | 2 | 2 |

### `page-en-us` — https://www.mozilla.org/en-US/

- **purpose**: form _(inferred, confidence 0.5)_ — a form with three or more controls
- **layout**: content -> content -> content -> content -> content -> content -> content -> collection -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 0  ·  status 200  ·  parent —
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
- screenshot: `f22_audit/live_mozilla/inspection/www.mozilla.org-en-US-d0.png`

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
- screenshot: `f22_audit/live_mozilla/inspection/www.mozilla.org-en-US-privacy-websites-c-d1.png`

## Components

| id | kind | pages | appears on | grouping | shape |
|---|---|---|---|---|---|
| `nav-primary-1` | navigation | 2 | `page-en-us`, `page-en-us-privacy-websites-cookie-settings` | identical | 23 links |
| `nav-footer-2` | footer-navigation | 2 | `page-en-us`, `page-en-us-privacy-websites-cookie-settings` | similar | 30 links |

## Design system

- **text_primary**: #000000
- **surface**: #ffffff
- **accent**: #000000

| colour | uses | pages |
|---|---|---|
| #000000 | 446 | 2 |
| #ffffff | 234 | 2 |
| #161616 | 11 | 2 |
| #fafafa | 9 | 2 |
| #b3b3b3 | 6 | 2 |
| #6d6d6d | 4 | 2 |
| #414141 | 3 | 1 |
| #d70022 | 1 | 1 |
| #faf0e6 | 1 | 1 |
| #fff1f8 | 1 | 1 |

- shared colours (≥ half the pages): #000000, #ffffff, #161616, #fafafa, #b3b3b3, #6d6d6d, #414141, #d70022, #faf0e6, #fff1f8
- page-specific colours: 0

| font stack | uses | pages |
|---|---|---|
| "Mozilla Text", "Helvetica Neue", Arial, X-LocaleSpecific, sans-serif | 620 | 2 |
| "Mozilla Headline", "Helvetica Neue", Arial, X-LocaleSpecific, sans-serif | 50 | 2 |

| role | size | weight | family |
|---|---|---|---|
| body | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |
| h1 | 56px | 600 | "Mozilla Headline", "Helvetica Neue", Ar |
| h2 | 24px | 600 | "Mozilla Headline", "Helvetica Neue", Ar |
| h3 | 32px | 600 | "Mozilla Headline", "Helvetica Neue", Ar |
| p | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |
| a | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |
| button | 16px | 700 | "Mozilla Text", "Helvetica Neue", Arial, |
| input | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |
| li | 16px | 400 | "Mozilla Text", "Helvetica Neue", Arial, |

- radii: 4px×5, 50%×4, 16px×2
- **breakpoints**: ["(forced-colors)", "(max-width: 768px)", "(max-width: 768px) and (prefers-reduced-motion: reduce)", "(min-height: 600px)", "(min-height: 600px) and (min-width: 1024px)", "(min-height: 600px) and (min-width: 768px)", "(min-height: 600px) and (prefers-reduced-motion: reduce)", "(min-width: 1024px)", "(min-width: 1024px) and (prefers-reduced-motion: no-preference)", "(min-width: 1312px)", "(min-width: 1440px)", "(min-width: 320px)", "(min-width: 480px)", "(min-width: 768px)", "(prefers-reduced-motion: reduce)", "screen and (max-width: 1023px)"] — media conditions read from CSSOM; layout thresholds are not inferred from them
- **dark mode**:  _(unknown: color-scheme preference was not measured; Phase 2 reads rendered styles only)_

## Assets (references only)

- images 13, stylesheets 6, icons 3, font files 0, font families 4
  - `https://www.mozilla.org/media/cms/images/MOZstill051_iRGo1AU.2e16d0ba.fill-400x200.jpg` alt='A woman holding her hand out and watching a butterfly spread its wings' pages=1
  - `https://www.mozilla.org/media/cms/images/download_1.39e371cc.fill-400x200.png` alt='State of Open Source AI' pages=1
  - `https://www.mozilla.org/media/img/logos/0din/logo-0din.50589c5926d2.svg` alt='' pages=2
  - `https://www.mozilla.org/media/img/logos/m24/lockup-black.f2ddba3f0724.svg` alt='Mozilla' pages=2
  - `https://www.mozilla.org/media/img/logos/m24/wordmark-white.2d673bb5b33a.svg` alt='' pages=1
  - `https://www.mozilla.org/media/img/logos/mdn/mdn-plus-logo.c615b46ca4ce.svg` alt='' pages=2

## Interactions

- forms 4, candidates 29, controls: aria_controls 10, aria_expanded 4, buttons 13, contenteditable 0, details 6, dialog_like 0
- links: 140 total, 51 internal, 12 external hosts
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
  - All products: `/en-US/products/` -> not inspected
  - Products: `/en-US/products/` -> not inspected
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
- page parents: `page-en-us` (top level), `page-en-us-privacy-websites-cookie-settings` (top level)

## Cross-page analysis

- thresholds: {"max_components": 40, "max_conflicts": 25, "nav_similarity": 0.8, "shared_token_ratio": 0.5}
- navigation regions shared across pages: 2
  - navigation on 2 page(s) (23 links, identical, similarity 1.0)
  - footer-navigation on 2 page(s) (30 links, similar, similarity 0.935)
- navigation regions on a single page: 2
- near-duplicate page groups: 0
- conflicting observations: 0

## Gaps (first 25)

- [page_limit] `https://www.mozilla.org/en-US/products/` — not inspected: the page budget was reached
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
- [cross_origin] `https://www.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://www.thunderbird.net/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://relay.firefox.com/??utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://tabstack.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — outside the inspected origin; recorded but never fetched

## Validation

- result: valid

| severity | code | path | message |
|---|---|---|---|
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[1].target` | internal target '/en-US/about/legal/' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[4].target` | internal target '/en-US/foundation/licensing/website-content/' is neither a page nor recorded in gaps |
| warning | nav.unresolved_internal_target | `$.information_architecture.footer_nav[8].target` | internal target '/locales/' is neither a page nor recorded in gaps |
| warning | coverage.limited | `$.limits.limits_hit` | the inspection stopped at its limits: pages |

## Artifacts

- inspection: `f22_audit\live_mozilla\inspection\inspection.json`
- specification: `website_spec.json`
- validation: `validation.json`
- summary: `website_spec.md`

