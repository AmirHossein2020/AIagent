# Inspection: http://127.0.0.1:60948/

- requested: `http://127.0.0.1:60948`
- entry: `http://127.0.0.1:60948/`
- origin: `http://127.0.0.1:60948`
- started: 2026-12-01T11:35:01+00:00  ·  finished: 2026-12-01T11:35:07+00:00
- duration: 5.84 s
- pages: 3 inspected, 0 failed, 0 skipped  ·  blocked requests: 0
- evidence: 30 observed facts, 10 inferred, 9 unknown  ·  evidence-per-observed-claim: 1.0

## Robots and limits
- robots.txt: status 404, allow_all=True, disallow_all=False, crawl_delay=0.0
- limits: pages<=4, depth<=1, deadline=120.0 s, delay=1.0 s

## Pages
| status | depth | url | sections | headings | forms | tables | images | links | time | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | `http://127.0.0.1:60948/` | 2 | 1 | 0 | 0 | 0 | 2 | 0.88s | ok |
| 200 | 1 | `http://127.0.0.1:60948/posts/` | 2 | 1 | 0 | 1 | 0 | 2 | 0.72s | ok |
| 200 | 1 | `http://127.0.0.1:60948/posts/new/` | 2 | 1 | 1 | 0 | 0 | 2 | 0.75s | ok |

### http://127.0.0.1:60948/
- title: 'Signal Desk'  ·  lang: ''
- landmarks: {"header": 0, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 0, "article": 0, "form": 0}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=11 links=0
  - section 1 `p` role=content heading='' text=41 links=0
- palette: rgb(0, 0, 0)×5, rgb(0, 0, 238)×2
- fonts: "Times New Roman"×7
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### http://127.0.0.1:60948/posts/
- title: 'Posts | Signal Desk'  ·  lang: ''
- landmarks: {"header": 0, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 0, "article": 0, "form": 0}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=5 links=0
  - section 1 `table` role=collection heading='' text=41 links=0
- table `html > body > main > table` rows=2 columns=['Title', 'Status'] sample=['Ship the release notes', 'draft']
- palette: rgb(0, 0, 0)×9, rgb(0, 0, 238)×2
- fonts: "Times New Roman"×11
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### http://127.0.0.1:60948/posts/new/
- title: 'New post | Signal Desk'  ·  lang: ''
- landmarks: {"header": 0, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 0, "article": 0, "form": 1}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=8 links=0
  - section 1 `form` role=form heading='' text=11 links=0
- form `POST http://127.0.0.1:60948/api/posts/` (3 controls): input[text]*=title, input[text]=body, button[submit]=(unlabelled)
- palette: rgb(0, 0, 0)×8, rgb(0, 0, 238)×2, rgb(255, 255, 255)×2, rgb(240, 240, 240)×1
- fonts: "Times New Roman"×7, Arial×3
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

## Evidence integrity
- every observed fact carries evidence; no inferred fact is missing a confidence
