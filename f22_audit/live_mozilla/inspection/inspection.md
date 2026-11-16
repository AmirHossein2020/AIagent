# Inspection: https://www.mozilla.org/en-US/

- requested: `https://www.mozilla.org/en-US/`
- entry: `https://www.mozilla.org/en-US/`
- origin: `https://www.mozilla.org`
- started: 2026-11-15T19:39:56+00:00  ·  finished: 2026-11-15T19:40:14+00:00
- duration: 17.28 s
- pages: 2 inspected, 0 failed, 67 skipped  ·  blocked requests: 0
- evidence: 26 observed facts, 43 inferred, 0 unknown  ·  evidence-per-observed-claim: 1.0
- limits hit: pages

## Robots and limits
- robots.txt: status 200, allow_all=False, disallow_all=False, crawl_delay=0.0
- limits: pages<=2, depth<=1, deadline=100.0 s, delay=1.0 s

## Pages
| status | depth | url | sections | headings | forms | tables | images | links | time | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | `https://www.mozilla.org/en-US/` | 9 | 40 | 2 | 0 | 12 | 82 | 8.99s | ok |
| 200 | 1 | `https://www.mozilla.org/en-US/privacy/websites/cookie-settings/` | 3 | 37 | 2 | 0 | 11 | 58 | 3.81s | ok |

### https://www.mozilla.org/en-US/
- title: 'Mozilla - Internet for people, not profit (US)'  ·  lang: 'en'
- description: 'We’re working to put control of the internet back in the hands of the people using it.'
- landmarks: {"header": 5, "nav": 1, "main": 1, "footer": 2, "aside": 1, "section": 29, "article": 0, "form": 2}
- headings: 40 (sampled to 40) (h1: 1) levels=[2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 3, 3, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='h1: Welcome to Mozilla' text=143 links=1
  - section 1 `div` role=content heading='' text=0 links=0
  - section 2 `div` role=content heading='h2: Love the internet again' text=748 links=8
  - section 3 `div` role=content heading='h2: Build A Better Future' text=390 links=1
  - section 4 `div` role=content heading='' text=0 links=0
  - section 5 `section` role=content heading='h2: Explore issues shaping the technology landscape' text=241 links=2
  - section 6 `section` role=content heading='h2: State of Mozilla' text=221 links=1
  - section 7 `section` role=collection heading='h2: AI for the people' text=1096 links=6
- form `POST https://abdri3ttkb.execute-api.us-east-2.amazonaws.com/api/newsletter/mozillaorg` (7 controls): input[checkbox]=Mozilla Foundation, input[hidden]=https://www.mozilla.org/en-US/, input[email]*=Your email address:, select[select-one]*=Select country or region:, select[select-one]*=Select language:, input[checkbox]*=I’m okay with Mozilla handling my info as explained in this Privacy Notice, button[submit]=(unlabelled)
- form `GET https://www.mozilla.org/en-US/#` (1 controls): select[select-one]=Language
- images: 22 on the page, 12 sampled, 0 without an alt attribute
  - `https://www.mozilla.org/media/img/logos/m24/lockup-black.f2ddba3f0724.svg` alt='Mozilla' natural=[300, 72]
  - `https://www.mozilla.org/media/protocol/img/logos/firefox/browser/logo.eb1324e444` alt='' natural=[512, 512]
  - `https://www.mozilla.org/media/protocol/img/logos/mozilla/vpn/logo.c648f487bfb8.s` alt='' natural=[80, 80]
- palette: rgb(0, 0, 0)×272, rgb(255, 255, 255)×151, rgb(22, 22, 22)×7, rgb(250, 250, 250)×7, rgb(65, 65, 65)×3, rgb(179, 179, 179)×3
- fonts: "Mozilla Text", "Helvetica Neue", Arial, X-LocaleSpecific, sans-serif×383, "Mozilla Headline", "Helvetica Neue", Arial, X-LocaleSpecific, sans-serif×34
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 24
- screenshot: `f22_audit/live_mozilla/inspection/www.mozilla.org-en-US-d0.png`
- console: 1 message(s), first: error: The Content Security Policy directive 'upgrade-insecure-requests' is ignored when delivered in a report-only poli
- failed requests: 1, first: image https://www.mozilla.org/media/cms/images/MOZstill051_iRGo1AU.2e16d0ba.fill-400x200.jpg: net::ERR_ABORTED

### https://www.mozilla.org/en-US/privacy/websites/cookie-settings/
- title: 'Cookie settings — Mozilla'  ·  lang: 'en'
- description: 'This page describes the different types of Cookies that Mozilla may use, and gives you control over which types of data you agree to Mozilla collecting.'
- landmarks: {"header": 1, "nav": 2, "main": 1, "footer": 1, "aside": 1, "section": 24, "article": 0, "form": 2}
- headings: 37 (h1: 1) levels=[2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 2, 3, 4, 4, 3, 4, 4, 3, 4, 4, 2, 2, 2, 2, 2, 2]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='h1: Cookie settings' text=579 links=0
  - section 1 `form` role=form heading='h2: How Mozilla uses Cookies' text=295 links=0
  - section 2 `section` role=content heading='h2: Our privacy notice' text=204 links=1
- form `GET https://www.mozilla.org/en-US/privacy/websites/cookie-settings/` (5 controls): input[radio]=I Agree, input[radio]=I Do Not Agree, input[radio]=I Agree, input[radio]=I Do Not Agree, button[submit]=(unlabelled)
- form `GET https://www.mozilla.org/en-US/privacy/websites/cookie-settings/#` (1 controls): select[select-one]=Language
- images: 11 on the page, 11 sampled, 0 without an alt attribute
  - `https://www.mozilla.org/media/img/logos/m24/lockup-black.f2ddba3f0724.svg` alt='Mozilla' natural=[300, 72]
  - `https://www.mozilla.org/media/protocol/img/logos/firefox/browser/logo.eb1324e444` alt='' natural=[0, 0]
  - `https://www.mozilla.org/media/protocol/img/logos/mozilla/vpn/logo.c648f487bfb8.s` alt='' natural=[0, 0]
- palette: rgb(0, 0, 0)×174, rgb(255, 255, 255)×83, rgb(22, 22, 22)×4, rgb(179, 179, 179)×3, rgb(109, 109, 109)×2, rgb(250, 250, 250)×2
- fonts: "Mozilla Text", "Helvetica Neue", Arial, X-LocaleSpecific, sans-serif×237, "Mozilla Headline", "Helvetica Neue", Arial, X-LocaleSpecific, sans-serif×16
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 23
- screenshot: `f22_audit/live_mozilla/inspection/www.mozilla.org-en-US-privacy-websites-c-d1.png`
- console: 1 message(s), first: error: The Content Security Policy directive 'upgrade-insecure-requests' is ignored when delivered in a report-only poli

## Skipped
- by reason: cross_origin×48, depth×12, page_limit×7
- [page_limit] `https://www.mozilla.org/en-US/products/` — max_pages 2 reached
- [cross_origin] `https://www.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://www.firefox.com is outside https://www.mozilla.org
- [page_limit] `https://www.mozilla.org/en-US/products/vpn/` — max_pages 2 reached
- [page_limit] `https://www.mozilla.org/en-US/products/monitor/` — max_pages 2 reached
- [cross_origin] `https://relay.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://relay.firefox.com is outside https://www.mozilla.org
- [cross_origin] `https://developer.mozilla.org/plus?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://developer.mozilla.org is outside https://www.mozilla.org
- [cross_origin] `https://www.thunderbird.net/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://www.thunderbird.net is outside https://www.mozilla.org
- [cross_origin] `https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://0din.ai is outside https://www.mozilla.org
- [cross_origin] `https://tabstack.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://tabstack.ai is outside https://www.mozilla.org
- [cross_origin] `https://otari.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://otari.ai is outside https://www.mozilla.org
- [page_limit] `https://www.mozilla.org/en-US/about/` — max_pages 2 reached
- [page_limit] `https://www.mozilla.org/en-US/about/manifesto/` — max_pages 2 reached
- [page_limit] `https://www.mozilla.org/en-US/contribute/` — max_pages 2 reached
- [cross_origin] `https://blog.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — https://blog.mozilla.org is outside https://www.mozilla.org
- [cross_origin] `https://www.mozillafoundation.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — https://www.mozillafoundation.org is outside https://www.mozilla.org
- [cross_origin] `https://www.mozilla.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — https://www.mozilla.ai is outside https://www.mozilla.org
- [cross_origin] `https://mozilla.vc/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — https://mozilla.vc is outside https://www.mozilla.org
- [page_limit] `https://www.mozilla.org/en-US/advertising/` — max_pages 2 reached
- [cross_origin] `https://builders.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — https://builders.mozilla.org is outside https://www.mozilla.org
- [cross_origin] `https://newproducts.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us` — https://newproducts.mozilla.org is outside https://www.mozilla.org
- [cross_origin] `https://www.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — https://www.firefox.com is outside https://www.mozilla.org
- [cross_origin] `https://www.thunderbird.net/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — https://www.thunderbird.net is outside https://www.mozilla.org
- [cross_origin] `https://relay.firefox.com/??utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — https://relay.firefox.com is outside https://www.mozilla.org
- [cross_origin] `https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — https://0din.ai is outside https://www.mozilla.org
- [cross_origin] `https://tabstack.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — https://tabstack.ai is outside https://www.mozilla.org
- [cross_origin] `https://www.mozillafoundation.org/en/join-us/?utm_medium=referral&utm_source=www.mozilla.org&utm_campaign=home&utm_content=text_build-a-better-future&utm_term=en` — https://www.mozillafoundation.org is outside https://www.mozilla.org
- [cross_origin] `https://stateofopensource.ai/` — https://stateofopensource.ai is outside https://www.mozilla.org
- [cross_origin] `https://newsletter.ownersnotrenters.com/` — https://newsletter.ownersnotrenters.com is outside https://www.mozilla.org
- [cross_origin] `https://stateof.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — https://stateof.mozilla.org is outside https://www.mozilla.org
- [cross_origin] `https://blog.mozilla.org/en/firefox/come-back-to-firefox/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=home` — https://blog.mozilla.org is outside https://www.mozilla.org
- [cross_origin] `https://mozilladatacollective.com/` — https://mozilladatacollective.com is outside https://www.mozilla.org
- [cross_origin] `https://thunderbolt.io/` — https://thunderbolt.io is outside https://www.mozilla.org
- [depth] `https://www.mozilla.org/en-US/products/` — depth 2 exceeds max_depth 1
- [cross_origin] `https://www.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://www.firefox.com is outside https://www.mozilla.org
- [depth] `https://www.mozilla.org/en-US/products/vpn/` — depth 2 exceeds max_depth 1
- [depth] `https://www.mozilla.org/en-US/products/monitor/` — depth 2 exceeds max_depth 1
- [cross_origin] `https://relay.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://relay.firefox.com is outside https://www.mozilla.org
- [cross_origin] `https://developer.mozilla.org/plus?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://developer.mozilla.org is outside https://www.mozilla.org
- [cross_origin] `https://www.thunderbird.net/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://www.thunderbird.net is outside https://www.mozilla.org
- [cross_origin] `https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products` — https://0din.ai is outside https://www.mozilla.org

## Evidence integrity
- every observed fact carries evidence; no inferred fact is missing a confidence
