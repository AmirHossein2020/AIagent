# Inspection: http://127.0.0.1:59452/

- requested: `http://127.0.0.1:59452`
- entry: `http://127.0.0.1:59452/`
- origin: `http://127.0.0.1:59452`
- started: 2026-12-05T15:20:09+00:00  ·  finished: 2026-12-05T15:20:15+00:00
- duration: 6.19 s
- pages: 3 inspected, 0 failed, 0 skipped  ·  blocked requests: 0
- evidence: 30 observed facts, 10 inferred, 9 unknown  ·  evidence-per-observed-claim: 1.0

## Robots and limits
- robots.txt: status 404, allow_all=True, disallow_all=False, crawl_delay=0.0
- limits: pages<=4, depth<=1, deadline=120.0 s, delay=1.0 s

## Pages
| status | depth | url | sections | headings | forms | tables | images | links | time | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | `http://127.0.0.1:59452/` | 2 | 1 | 0 | 0 | 0 | 2 | 1.03s | ok |
| 200 | 1 | `http://127.0.0.1:59452/orders/` | 2 | 1 | 0 | 0 | 0 | 2 | 0.67s | ok |
| 200 | 1 | `http://127.0.0.1:59452/orders/new/` | 2 | 1 | 1 | 0 | 0 | 2 | 0.72s | ok |

### http://127.0.0.1:59452/
- title: 'Lantern Goods'  ·  lang: ''
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 1, "article": 0, "form": 0}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=13 links=0
  - section 1 `p` role=content heading='' text=42 links=0
- palette: rgb(0, 0, 0)×7, rgb(0, 0, 238)×2
- fonts: "Times New Roman"×9
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### http://127.0.0.1:59452/orders/
- title: 'orders | Lantern Goods'  ·  lang: ''
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 0, "article": 0, "form": 0}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=6 links=0
  - section 1 `ul` role=collection heading='' text=199 links=0
- palette: rgb(0, 0, 0)×13, rgb(0, 0, 238)×2
- fonts: "Times New Roman"×15
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### http://127.0.0.1:59452/orders/new/
- title: 'New order | Lantern Goods'  ·  lang: ''
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 0, "article": 0, "form": 1}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=9 links=0
  - section 1 `form` role=form heading='' text=29 links=0
- form `POST http://127.0.0.1:59452/api/orders/` (3 controls): input[text]*=Product, input[number]*=Quantity, button[submit]=(unlabelled)
- palette: rgb(0, 0, 0)×11, rgb(0, 0, 238)×2, rgb(255, 255, 255)×2, rgb(240, 240, 240)×1
- fonts: "Times New Roman"×10, Arial×3
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

## Evidence integrity
- every observed fact carries evidence; no inferred fact is missing a confidence
