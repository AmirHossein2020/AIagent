# Website specification: خرید عروسک دست‌ساز و باکس هدیه | عروسک‌های دوکا

- source: `https://dukadoll.com/`
- entry: `https://dukadoll.com/`  ·  origin: `https://dukadoll.com`
- reconstruction id: `rec-babaab59c77e`  ·  spec_version: 1.0
- built from inspection: `f23_audit\dukadoll.com\inspection\inspection.json`
- inspected: 2026-12-05T22:38:29+00:00 → 2026-12-05T22:39:06+00:00 (36.89 s)
- pages: 8  ·  components: 2  ·  facts: 40 observed / 104 inferred / 7 unknown  ·  evidence per observed claim: 1.0
- validation: valid, 1 warning(s)

## Identity

- **title**: خرید عروسک دست‌ساز و باکس هدیه | عروسک‌های دوکا
- **purpose**: content_site _(inferred, confidence 0.4)_ — 3 of 8 pages classified as content by structural signals
- **audience**:  _(unknown: no semantic model in Phase 3; audience inference belongs to Phase 4's analyst)_
- **language**: fa

## Coverage and limitations
- pages inspected 8, failed 0, skipped 98, blocked requests 0
- limits: pages<=8, depth<=1, deadline 180.0 s  ·  hits: pages
- gaps by reason: absent×1, cross_origin×16, depth×80, page_limit×2

## Page inventory

| id | depth | route | title | parent | sections | forms | components |
|---|---|---|---|---|---|---|---|
| `page-root` | 0 | `/` | خرید عروسک دست‌ساز و باکس هدیه \|… | — | 2 | 0 | 2 |
| `page-blog` | 1 | `/blog` | مجله دوکا \| راهنمای انتخاب عروسک و… | page-root | 2 | 0 | 2 |
| `page-customize` | 1 | `/customize` | باکستو بچین \| عروسک و لوازم دوکا | page-root | 3 | 0 | 2 |
| `page-duka-game` | 1 | `/duka-game` | دوکا بازی \| پرو لباس و چیدن باکس عروسک | page-root | 3 | 0 | 0 |
| `page-products-doll-bedding` | 1 | `/products/doll-bedding` | سرویس خواب عروسک \| تشک و رختخواب… | page-root | 3 | 0 | 2 |
| `page-products-doll-clothes` | 1 | `/products/doll-clothes` | خرید لباس عروسک؛ پیراهن، بیلر و پالتو… | page-root | 3 | 0 | 2 |
| `page-products-dolls` | 1 | `/products/dolls` | خرید عروسک دست‌ساز ایرانی؛ مدل‌ها و… | page-root | 3 | 0 | 2 |
| `page-ready-boxes` | 1 | `/ready-boxes` | خرید باکس هدیه عروسک؛ مدل‌های آماده و… | page-root | 5 | 0 | 2 |

### `page-root` — https://dukadoll.com/

- **purpose**: unknown _(unknown: no structural signal in this inspection)_
- **layout**: presentation -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 0  ·  status 200  ·  parent —
  - section 0 `div` role=presentation text=387 links=0 heading='h2: 💕 قسطی بخر یا ۱۰٪ تخفیف بگیر!'
  - section 1 `section` role=content text=283 links=10 heading='h1: عروسک\u200cهای دست\u200cساز دوکا و باکس هدیهٔ اختصاصی'
- screenshot: `f23_audit/dukadoll.com/inspection/dukadoll.com-d0.png`

### `page-blog` — https://dukadoll.com/blog

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: hero -> collection _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=hero text=120 links=0 heading='h1: مقاله\u200cها و راهنماهای دوکا'
  - section 1 `div` role=collection text=1472 links=7 heading='h2: کادو برای دختر بچه چی بخریم؟ ۳۰ ایده هدیه از ۳ تا ۱۰ سالگی'
- screenshot: `f23_audit/dukadoll.com/inspection/dukadoll.com-blog-d1.png`

### `page-customize` — https://dukadoll.com/customize

- **purpose**: unknown _(unknown: no structural signal in this inspection)_
- **layout**: content -> cards -> cards _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `section` role=content text=50 links=0
  - section 1 `section` role=cards text=633 links=9 heading='h1: انتخاب عروسک'
  - section 2 `section` role=cards text=125 links=0 heading='h2: \u200cنمایش انتخاب\u200cها'
- screenshot: `f23_audit/dukadoll.com/inspection/dukadoll.com-customize-d1.png`

### `page-duka-game` — https://dukadoll.com/duka-game

- **purpose**: unknown _(unknown: no structural signal in this inspection)_
- **layout**: content -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `div` role=content text=0 links=0
  - section 1 `iframe` role=content text=0 links=0
  - section 2 `next-route-announcer` role=content text=0 links=0
- screenshot: `f23_audit/dukadoll.com/inspection/dukadoll.com-duka-game-d1.png`

### `page-products-doll-bedding` — https://dukadoll.com/products/doll-bedding

- **purpose**: unknown _(unknown: no structural signal in this inspection)_
- **layout**: header -> content -> cta _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `header` role=header text=293 links=1 heading='h1: سرویس خواب و رختخواب عروسک دوکا'
  - section 1 `section` role=content text=824 links=48 heading='h2: سرویس\u200cهای خواب عروسک'
  - section 2 `section` role=cta text=157 links=1 heading='h2: انتخاب سرویس خواب عروسک'
- list:ul items=4 shape=[]
- screenshot: `f23_audit/dukadoll.com/inspection/dukadoll.com-products-doll-bedding-d1.png`

### `page-products-doll-clothes` — https://dukadoll.com/products/doll-clothes

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: header -> content -> cta _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `header` role=header text=281 links=1 heading='h1: لباس عروسک دوکا'
  - section 1 `section` role=content text=1775 links=117 heading='h2: لباس\u200cهای عروسک دوکا'
  - section 2 `section` role=cta text=145 links=1 heading='h2: انتخاب لباس عروسک'
- list:ul items=4 shape=[]
- screenshot: `f23_audit/dukadoll.com/inspection/dukadoll.com-products-doll-clothes-d1.png`

### `page-products-dolls` — https://dukadoll.com/products/dolls

- **purpose**: unknown _(unknown: no structural signal in this inspection)_
- **layout**: header -> content -> cta _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `header` role=header text=309 links=1 heading='h1: عروسک دست ساز ایرانی دوکا'
  - section 1 `section` role=content text=582 links=27 heading='h2: مدل\u200cهای عروسک دوکا'
  - section 2 `section` role=cta text=159 links=1 heading='h2: انتخاب عروسک و ساخت باکس'
- list:ul items=4 shape=[]
- screenshot: `f23_audit/dukadoll.com/inspection/dukadoll.com-products-dolls-d1.png`

### `page-ready-boxes` — https://dukadoll.com/ready-boxes

- **purpose**: content _(inferred, confidence 0.45)_ — long body text
- **layout**: content -> content -> collection -> content -> content _(inferred, confidence 0.55)_ — section order with role labels; roles are class/tag heuristics
- depth 1  ·  status 200  ·  parent page-root
  - section 0 `section` role=content text=11 links=8
  - section 1 `div` role=content text=76 links=0 heading='h1: باکس آمادهٔ عروسک دوکا؛ هدیه\u200cای به سلیقهٔ شما'
  - section 2 `div` role=collection text=2845 links=102 heading='h2: باکس یلدایی'
  - section 3 `section` role=content text=91 links=1
  - section 4 `a` role=content text=19 links=0
- screenshot: `f23_audit/dukadoll.com/inspection/dukadoll.com-ready-boxes-d1.png`

## Components

| id | kind | pages | appears on | grouping | shape |
|---|---|---|---|---|---|
| `nav-primary-1` | navigation | 7 | `page-blog`, `page-customize`, `page-products-doll-bedding`, `page-products-doll-clothes`, `page-products-dolls`, `page-ready-boxes` | identical | 8 links |
| `nav-primary-2` | navigation | 7 | `page-blog`, `page-customize`, `page-products-doll-bedding`, `page-products-doll-clothes`, `page-products-dolls`, `page-ready-boxes` | identical | 2 links |

## Design system

- **text_primary**: #23152d
- **surface**: #f7f5f9
- **accent**: #23152d

| colour | uses | pages |
|---|---|---|
| #23152d | 789 | 8 |
| #ffffff | 381 | 7 |
| #6f4bf2 | 76 | 4 |
| #cf5b87 | 73 | 4 |
| #fff0f6 | 73 | 4 |
| #b98b9c | 67 | 1 |
| #000000 | 64 | 1 |
| #9b96a3 | 64 | 3 |
| #fbfaff | 64 | 3 |
| #efd3dd | 51 | 1 |
| #4a2d3a | 48 | 6 |
| #3f2632 | 46 | 3 |

- shared colours (≥ half the pages): #23152d, #ffffff, #6f4bf2, #cf5b87, #fff0f6, #4a2d3a, #f7f5f9, #fffafb
- page-specific colours: 28

| font stack | uses | pages |
|---|---|---|
| iranSansX, "iranSansX Fallback", Arial, Tahoma, Vazirmatn, IRANYekanX, Tahoma, Arial, sans-serif | 1440 | 8 |
| IRANSansX, IRANSans, Tahoma, Arial, sans-serif | 48 | 1 |
| "Comic Sans MS", "Brush Script MT", cursive | 14 | 7 |
| Arial, sans-serif | 8 | 7 |

| role | size | weight | family |
|---|---|---|---|
| body | 15px | 400 | iranSansX, "iranSansX Fallback", Arial, |
| h1 | 38px | 950 | iranSansX, "iranSansX Fallback", Arial, |
| h2 | 21px | 800 | iranSansX, "iranSansX Fallback", Arial, |
| h3 | 17px | 950 | iranSansX, "iranSansX Fallback", Arial, |
| p | 13px | 950 | iranSansX, "iranSansX Fallback", Arial, |
| a | 15px | 400 | iranSansX, "iranSansX Fallback", Arial, |
| button | 13.3333px | 500 | iranSansX, "iranSansX Fallback", Arial, |
| li | 12px | 850 | iranSansX, "iranSansX Fallback", Arial, |

- radii: 999px×258, 22px×80, 18px×68, 16px×63, 50%×49, 30px×26
- **breakpoints**: ["(max-width: 1050px)", "(max-width: 340px)", "(max-width: 360px)", "(max-width: 410px)", "(max-width: 430px)", "(max-width: 520px)", "(max-width: 560px)", "(max-width: 620px)", "(max-width: 760px)", "(max-width: 780px)", "(min-width: 760px)", "(min-width: 901px)", "(prefers-reduced-motion: reduce)"] — media conditions read from CSSOM; layout thresholds are not inferred from them
- **dark mode**:  _(unknown: color-scheme preference was not measured; Phase 2 reads rendered styles only)_

## Assets (references only)

- images 56, stylesheets 1, icons 1, font files 0, font families 2
  - `https://dukadoll.com/_next/image?url=%2Fduka-logo.webp&w=56&q=75` alt='لوگو دوکا' pages=7
  - `https://dukadoll.com/_next/image?url=%2Fhome-custom-box-icon-tight.webp&w=360&q=75` alt='چیدن باکس مطابق با سلیقه شما' pages=1
  - `https://dukadoll.com/_next/image?url=%2Fhome-ready-box-icon.webp&w=360&q=75` alt='باکس آماده دوکا' pages=1
  - `https://dukadoll.com/api/home-hero?key=home%2F1790498222778-850632e4-4230-451d-960c-52692de000e0-760.webp` alt='عروسک\u200cهای دوکا' pages=1
  - `https://dukadoll.com/api/image-proxy?src=http%3A%2F%2Fimages.dukadoll.ir%2Fblog%2F1785237150613-a0c57757-839c-4b97-ac7d-b7f4d17398c6.jpg&w=520&q=90` alt='داستان شکل\u200cگیری دوکا دال از یک اتاق' pages=1
  - `https://dukadoll.com/api/image-proxy?src=http%3A%2F%2Fimages.dukadoll.ir%2Fproducts%2F1784306630456-0fd289f6-0eab-429e-ae56-d0d51fccb44a.jpg&w=420&q=82` alt='تشک سبز' pages=1

## Interactions

- forms 0, candidates 34, controls: aria_controls 0, aria_expanded 7, buttons 146, contenteditable 0, details 0, dialog_like 1
- links: 427 total, 409 internal, 4 external hosts
- unobserved: no control was activated: clicks, toggles and menus are counted, never exercised
- unobserved: no form was submitted, so validation behaviour and error surfaces are unobserved
- unobserved: client-side state transitions (tabs, modals, accordions) are unobserved
- unobserved: hover, focus and disabled visual states were not measured
- unobserved: sorting, filtering, search and pagination behaviour is unobserved
- unobserved: authenticated and access-controlled areas were not inspected

## Information architecture

- primary navigation: 8 destination(s)
  - خانه: `/` -> `page-root`
  - مجله دوکا: `/blog` -> `page-blog`
  - باکس اختصاصی شما: `/customize` -> `page-customize`
  - دوکا بازی: `/duka-game` -> `page-duka-game`
  - سرویس خواب عروسک: `/products/doll-bedding` -> `page-products-doll-bedding`
  - لباس عروسک: `/products/doll-clothes` -> `page-products-doll-clothes`
  - عروسک دست‌ساز: `/products/dolls` -> `page-products-dolls`
  - باکس آماده: `/ready-boxes` -> `page-ready-boxes`
- footer navigation: 5 destination(s)
  - درباره ما: `/about` -> not inspected
  - بلاگ: `/blog` -> `page-blog`
  - راهنمای خرید: `/buying-guide` -> not inspected
  - Telegram: `https://t.me/duka_doll` -> not inspected
  - Instagram: `https://www.instagram.com/duka_doll?igsh=azA3b3M0NzFkeDU=` -> not inspected
- page parents: `page-blog` (top level), `page-customize` (top level), `page-duka-game` (top level), `page-products-doll-bedding` (top level), `page-products-doll-clothes` (top level), `page-products-dolls` (top level), `page-ready-boxes` (top level), `page-root` (top level)

## Cross-page analysis

- thresholds: {"max_components": 40, "max_conflicts": 25, "nav_similarity": 0.8, "shared_token_ratio": 0.5}
- navigation regions shared across pages: 2
  - navigation on 7 page(s) (8 links, identical, similarity 1.0)
  - navigation on 7 page(s) (2 links, identical, similarity 1.0)
- navigation regions on a single page: 5
- near-duplicate page groups: 0
- conflicting observations: 1
  - asset:https://dukadoll.com/_next/image?url=%2Fduka-logo.webp&w=56&q=75 resolved by: first observation by page id is kept; every value is recorded here

## Gaps (first 25)

- [cross_origin] `https://trustseal.enamad.ir/?id=704670&Code=SXvpQL7jUXxuBSNW7IaX18xblQriaFCU` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://xoagency.ir/` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://www.instagram.com/duka_doll?igsh=azA3b3M0NzFkeDU=` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://t.me/duka_doll` — outside the inspected origin; recorded but never fetched
- [page_limit] `https://dukadoll.com/about` — not inspected: the page budget was reached
- [page_limit] `https://dukadoll.com/buying-guide` — not inspected: the page budget was reached
- [cross_origin] `https://trustseal.enamad.ir/?id=704670&Code=SXvpQL7jUXxuBSNW7IaX18xblQriaFCU` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://xoagency.ir/` — outside the inspected origin; recorded but never fetched
- [depth] `https://dukadoll.com/product/mahrokh-olive-doll-brown-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/product/ana-doll-brown-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/product/goli-doll-pink-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/product/kamand-doll-black-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/product/asal-doll-honey-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/product/mahrokh-henna-doll-brown-straight-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/product/avish-doll-pink-silky-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/product/sormeh-doll-black-silky-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/product/elsa-doll-blond-hair?from=customize&step=DOLL` — not inspected: beyond the configured crawl depth
- [cross_origin] `https://trustseal.enamad.ir/?id=704670&Code=SXvpQL7jUXxuBSNW7IaX18xblQriaFCU` — outside the inspected origin; recorded but never fetched
- [cross_origin] `https://xoagency.ir/` — outside the inspected origin; recorded but never fetched
- [depth] `https://dukadoll.com/ready-boxes/mahrokh-summer-nights-set` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/ready-boxes/goli-cherry-blossom` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/ready-boxes/goli-doll-mahak-set` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/ready-boxes/yalda-doll` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/ready-boxes/asal-chocolate-doll-box` — not inspected: beyond the configured crawl depth
- [depth] `https://dukadoll.com/ready-boxes/mahrokh-doll-sea-set` — not inspected: beyond the configured crawl depth

## Validation

- result: valid

| severity | code | path | message |
|---|---|---|---|
| warning | coverage.limited | `$.limits.limits_hit` | the inspection stopped at its limits: pages |

## Artifacts

- inspection: `f23_audit\dukadoll.com\inspection\inspection.json`
- specification: `website_spec.json`
- validation: `validation.json`
- summary: `website_spec.md`

