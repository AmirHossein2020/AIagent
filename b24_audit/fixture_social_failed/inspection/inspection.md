# Inspection: http://127.0.0.1:13660/

- requested: `http://127.0.0.1:13660`
- entry: `http://127.0.0.1:13660/`
- origin: `http://127.0.0.1:13660`
- started: 2026-12-02T08:25:52+00:00  ·  finished: 2026-12-02T08:25:58+00:00
- duration: 6.08 s
- pages: 3 inspected, 0 failed, 0 skipped  ·  blocked requests: 0
- evidence: 30 observed facts, 10 inferred, 9 unknown  ·  evidence-per-observed-claim: 1.0

## Robots and limits
- robots.txt: status 404, allow_all=True, disallow_all=False, crawl_delay=0.0
- limits: pages<=4, depth<=1, deadline=120.0 s, delay=1.0 s

## Pages
| status | depth | url | sections | headings | forms | tables | images | links | time | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | `http://127.0.0.1:13660/` | 2 | 1 | 0 | 0 | 0 | 2 | 0.89s | ok |
| 200 | 1 | `http://127.0.0.1:13660/posts/` | 2 | 1 | 0 | 0 | 0 | 2 | 0.78s | ok |
| 200 | 1 | `http://127.0.0.1:13660/posts/new/` | 2 | 1 | 1 | 0 | 0 | 2 | 0.77s | ok |

### http://127.0.0.1:13660/
- title: 'Common Room'  ·  lang: ''
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 1, "article": 0, "form": 0}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=11 links=0
  - section 1 `p` role=content heading='' text=56 links=0
- palette: rgb(0, 0, 0)×7, rgb(0, 0, 238)×2
- fonts: "Times New Roman"×9
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### http://127.0.0.1:13660/posts/
- title: 'posts | Common Room'  ·  lang: ''
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 0, "article": 0, "form": 0}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=5 links=0
  - section 1 `ul` role=collection heading='' text=191 links=0
- palette: rgb(0, 0, 0)×13, rgb(0, 0, 238)×2
- fonts: "Times New Roman"×15
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### http://127.0.0.1:13660/posts/new/
- title: 'New post | Common Room'  ·  lang: ''
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 0, "aside": 0, "section": 0, "article": 0, "form": 1}
- headings: 1 (h1: 1) levels=[1]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=8 links=0
  - section 1 `form` role=form heading='' text=22 links=0
- form `POST http://127.0.0.1:13660/api/posts/` (3 controls): input[text]*=Title, input[text]=Body, button[submit]=(unlabelled)
- palette: rgb(0, 0, 0)×11, rgb(0, 0, 238)×2, rgb(255, 255, 255)×2, rgb(240, 240, 240)×1
- fonts: "Times New Roman"×10, Arial×3
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- unavailable: identity.lang (absent) — no lang attribute
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

## Evidence integrity
- every observed fact carries evidence; no inferred fact is missing a confidence
