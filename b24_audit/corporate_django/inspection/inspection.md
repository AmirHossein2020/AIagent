# Inspection: https://www.djangoproject.com/

- requested: `https://www.djangoproject.com/`
- entry: `https://www.djangoproject.com/`
- origin: `https://www.djangoproject.com`
- started: 2026-12-02T07:12:02+00:00  ·  finished: 2026-12-02T07:13:07+00:00
- duration: 65.2 s
- pages: 8 inspected, 0 failed, 169 skipped  ·  blocked requests: 0
- evidence: 89 observed facts, 127 inferred, 15 unknown  ·  evidence-per-observed-claim: 1.0
- limits hit: pages

## Robots and limits
- robots.txt: status 200, allow_all=False, disallow_all=False, crawl_delay=0.0
- limits: pages<=8, depth<=1, deadline=180.0 s, delay=1.0 s

## Pages
| status | depth | url | sections | headings | forms | tables | images | links | time | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | `https://www.djangoproject.com/` | 3 | 22 | 1 | 0 | 1 | 73 | 13.86s | ok |
| 200 | 1 | `https://www.djangoproject.com/start/overview/` | 5 | 8 | 1 | 0 | 0 | 59 | 4.02s | ok |
| 200 | 1 | `https://www.djangoproject.com/download/` | 14 | 20 | 1 | 3 | 6 | 156 | 8.28s | ok |
| 200 | 1 | `https://www.djangoproject.com/weblog/` | 3 | 40 | 1 | 0 | 5 | 349 | 3.97s | ok |
| 200 | 1 | `https://www.djangoproject.com/community/` | 11 | 29 | 1 | 0 | 10 | 155 | 4.64s | ok |
| 200 | 1 | `https://www.djangoproject.com/foundation/` | 14 | 23 | 1 | 2 | 10 | 111 | 4.33s | ok |
| 200 | 1 | `https://www.djangoproject.com/fundraising/` | 12 | 24 | 2 | 0 | 12 | 268 | 10.05s | ok |
| 200 | 1 | `https://www.djangoproject.com/sponsor/` | 5 | 19 | 1 | 0 | 0 | 76 | 4.22s | ok |

### https://www.djangoproject.com/
- title: 'The web framework for perfectionists with deadlines | Django'  ·  lang: 'en'
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 22 (h1: 1) levels=[1, 2, 3, 3, 2, 2, 3, 3, 4, 4, 4, 3, 3, 3, 3, 3, 2, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='h1: Meet Django' text=688 links=1
  - section 1 `div` role=content heading='h2: Join the Community' text=65 links=2
  - section 2 `a` role=content heading='' text=11 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=Search, input[hidden]=category, button[submit]=(unlabelled)
- images: 1 on the page, 1 sampled, 0 without an alt attribute
  - `https://static.djangoproject.com/img/fundraising-heart.cd6bb84ffd33.svg` alt='Support Django!' natural=[350, 300]
- palette: rgb(12, 60, 38)×103, rgb(241, 255, 247)×50, rgb(32, 170, 118)×31, rgb(43, 140, 103)×9, rgb(12, 75, 51)×7, rgb(255, 255, 255)×6
- fonts: Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif×198
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 10
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-d0.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### https://www.djangoproject.com/start/overview/
- title: 'Django overview | Django'  ·  lang: 'en'
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 8 (h1: 1) levels=[1, 2, 2, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=11 links=0
  - section 1 `p` role=content heading='' text=250 links=0
  - section 2 `dl` role=cards heading='' text=1126 links=4
  - section 3 `div` role=content heading='' text=23 links=1
  - section 4 `a` role=content heading='' text=11 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=Search, input[hidden]=category, button[submit]=(unlabelled)
- palette: rgb(12, 60, 38)×83, rgb(241, 255, 247)×49, rgb(32, 170, 118)×15, rgb(43, 140, 103)×9, rgb(255, 255, 255)×6, rgb(68, 183, 139)×6
- fonts: Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif×159
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 10
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-start-overview-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### https://www.djangoproject.com/download/
- title: 'Download Django | Django'  ·  lang: 'en'
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 20 (h1: 1) levels=[1, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 2, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=17 links=0
  - section 1 `p` role=content heading='' text=198 links=2
  - section 2 `h2` role=content heading='' text=41 links=0
  - section 3 `p` role=content heading='' text=93 links=2
  - section 4 `p` role=content heading='' text=14 links=0
  - section 5 `pre` role=content heading='' text=35 links=0
  - section 6 `p` role=content heading='' text=8 links=0
  - section 7 `pre` role=content heading='' text=31 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=Search, input[hidden]=category, button[submit]=(unlabelled)
- table `html > body > div:nth-of-type(2) > main > table:nth-of-type(1)` rows=4 columns=['Release Series', 'Latest Release', 'End of mainstream support1', 'End of extended support2'] sample=['Release Series', 'Latest Release', 'End of mainstream support1', 'End of extended support2']
- table `html > body > div:nth-of-type(2) > main > table:nth-of-type(2)` rows=4 columns=['Release Series', 'Release Date', 'End of mainstream support1', 'End of extended support2'] sample=['Release Series', 'Release Date', 'End of mainstream support1', 'End of extended support2']
- table `html > body > div:nth-of-type(2) > main > table:nth-of-type(3)` rows=21 columns=['Release Series', 'Latest Release', 'End of mainstream support1', 'End of extended support2'] sample=['Release Series', 'Latest Release', 'End of mainstream support1', 'End of extended support2']
- images: 6 on the page, 6 sampled, 0 without an alt attribute
  - `https://static.djangoproject.com/img/release-roadmap.50338b1c2a29.svg` alt='Django release roadmap' natural=[1050, 334]
  - `https://media.djangoproject.com/cache/7a/f9/7af9c770dc49465739a82c91a0eb3d51.png` alt='Sentry' natural=[0, 0]
  - `https://media.djangoproject.com/cache/c0/ea/c0ea128467983e64aab91cd27e7918c0.png` alt='JetBrains' natural=[0, 0]
- palette: rgb(12, 60, 38)×271, rgb(32, 170, 118)×113, rgb(241, 255, 247)×49, rgb(201, 240, 221)×9, rgb(43, 140, 103)×9, rgb(12, 75, 51)×5
- fonts: Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif×444
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 12
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-download-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### https://www.djangoproject.com/weblog/
- title: 'News & Events | Django'  ·  lang: 'en'
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 40 (sampled to 40) (h1: 1) levels=[1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 2]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `ul` role=collection heading='h2: Welcome Our Executive Director' text=2395 links=20
  - section 1 `div` role=navigation heading='' text=17 links=1
  - section 2 `a` role=content heading='' text=11 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=Search, input[hidden]=category, button[submit]=(unlabelled)
- images: 5 on the page, 5 sampled, 0 without an alt attribute
  - `https://static.djangoproject.com/img/fundraising-heart.cd6bb84ffd33.svg` alt='Support Django!' natural=[350, 300]
  - `https://media.djangoproject.com/cache/7a/f9/7af9c770dc49465739a82c91a0eb3d51.png` alt='Sentry' natural=[170, 156]
  - `https://media.djangoproject.com/cache/c0/ea/c0ea128467983e64aab91cd27e7918c0.png` alt='JetBrains' natural=[170, 170]
- palette: rgb(12, 60, 38)×447, rgb(32, 170, 118)×304, rgb(241, 255, 247)×49, rgb(68, 183, 139)×27, rgb(43, 140, 103)×9, rgb(12, 75, 51)×5
- fonts: Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif×835
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 12
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-weblog-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### https://www.djangoproject.com/community/
- title: 'Django Community | Django'  ·  lang: 'en'
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 29 (h1: 1) levels=[1, 2, 3, 3, 2, 3, 2, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 2, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=9 links=0
  - section 1 `h2` role=content heading='' text=8 links=0
  - section 2 `div` role=cta heading='h3: Forum - Post a question' text=46 links=2
  - section 3 `h2` role=content heading='' text=20 links=0
  - section 4 `div` role=cta heading='h3: Package Ecosystem' text=17 links=1
  - section 5 `h2` role=content heading='' text=12 links=0
  - section 6 `div` role=cta heading='h3: Report an issue' text=59 links=3
  - section 7 `h2` role=content heading='' text=16 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=Search, input[hidden]=category, button[submit]=(unlabelled)
- images: 10 on the page, 10 sampled, 0 without an alt attribute
  - `https://media.djangoproject.com/cache/7a/f9/7af9c770dc49465739a82c91a0eb3d51.png` alt='Sentry' natural=[170, 156]
  - `https://media.djangoproject.com/cache/c0/ea/c0ea128467983e64aab91cd27e7918c0.png` alt='JetBrains' natural=[170, 170]
  - `https://media.djangoproject.com/cache/71/4b/714b3473ed0cf3665f6b894d3be9491e.png` alt='Kraken Tech' natural=[170, 170]
- palette: rgb(12, 60, 38)×158, rgb(32, 170, 118)×124, rgb(241, 255, 247)×49, rgb(12, 75, 51)×11, rgb(43, 140, 103)×9, rgb(201, 240, 221)×7
- fonts: Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif×348
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 12
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-community-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### https://www.djangoproject.com/foundation/
- title: 'About the Django Software Foundation | Django'  ·  lang: 'en'
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 23 (h1: 1) levels=[1, 2, 2, 2, 3, 2, 2, 2, 3, 2, 2, 3, 3, 3, 3, 4, 4, 2, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=36 links=0
  - section 1 `p` role=content heading='' text=280 links=0
  - section 2 `p` role=content heading='' text=30 links=0
  - section 3 `ul` role=collection heading='' text=292 links=0
  - section 4 `h2` role=content heading='' text=19 links=1
  - section 5 `p` role=content heading='' text=244 links=2
  - section 6 `h2` role=content heading='' text=20 links=1
  - section 7 `p` role=content heading='' text=292 links=2
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=Search, input[hidden]=category, button[submit]=(unlabelled)
- table `html > body > div:nth-of-type(2) > main > div:nth-of-type(1) > table` rows=13 columns=[] sample=['', 'President', 'Vice President', 'Secretary', 'Treasurer', 'Board Members', '', '']
- table `html > body > div:nth-of-type(2) > main > div:nth-of-type(2) > table` rows=12 columns=[] sample=['', '', 'President', 'Secretary', 'Treasurer', 'Board Members']
- images: 10 on the page, 10 sampled, 0 without an alt attribute
  - `https://media.djangoproject.com/cache/7a/f9/7af9c770dc49465739a82c91a0eb3d51.png` alt='Sentry' natural=[170, 156]
  - `https://media.djangoproject.com/cache/c0/ea/c0ea128467983e64aab91cd27e7918c0.png` alt='JetBrains' natural=[170, 170]
  - `https://media.djangoproject.com/cache/71/4b/714b3473ed0cf3665f6b894d3be9491e.png` alt='Kraken Tech' natural=[170, 170]
- palette: rgb(12, 60, 38)×364, rgb(32, 170, 118)×68, rgb(241, 255, 247)×49, rgb(133, 157, 148)×15, rgb(43, 140, 103)×9, rgb(12, 75, 51)×5
- fonts: Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif×507
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 12
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-foundation-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### https://www.djangoproject.com/fundraising/
- title: 'Support Django | Django'  ·  lang: 'en'
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 1, "aside": 0, "section": 2, "article": 0, "form": 2}
- headings: 24 (h1: 1) levels=[1, 3, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 3, 2, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `h1` role=content heading='' text=39 links=0
  - section 1 `p` role=content heading='' text=63 links=1
  - section 2 `div` role=content heading='h3: Help us make it happen:' text=426 links=0
  - section 3 `hr` role=content heading='' text=0 links=0
  - section 4 `section` role=content heading='h2: Corporate sponsorship' text=194 links=2
  - section 5 `h2` role=content heading='' text=18 links=0
  - section 6 `ul` role=collection heading='' text=252 links=3
  - section 7 `h2` role=content heading='' text=43 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=Search, input[hidden]=category, button[submit]=(unlabelled)
- form `POST https://www.djangoproject.com/fundraising/` (5 controls): input[hidden]=aquKc5FLY0GYPooEWJxjNhjGmFcRUe02OiuWsewEAHPan4Ti1LAL0XeBm2vbR1S0, select[select-one]=Donation frequency:, select[select-one]=Donation amount:, input[hidden]=captcha, input[submit]=Donate monthly
- images: 61 on the page, 12 sampled, 0 without an alt attribute
  - `https://static.djangoproject.com/img/fundraising-heart.cd6bb84ffd33.svg` alt='' natural=[350, 300]
  - `https://media.djangoproject.com/cache/7a/f9/7af9c770dc49465739a82c91a0eb3d51.png` alt='Logo of company Sentry' natural=[170, 156]
  - `https://static.djangoproject.com/img/fundraising-heart.cd6bb84ffd33.svg` alt='Pixelated heart logo' natural=[350, 300]
- palette: rgb(12, 60, 38)×404, rgb(32, 170, 118)×224, rgb(241, 255, 247)×109, rgb(255, 255, 255)×9, rgb(43, 140, 103)×9, rgb(68, 183, 139)×7
- fonts: Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif×693
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=True (scroll 399 / client 390), hidden links 10
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-fundraising-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

### https://www.djangoproject.com/sponsor/
- title: 'Sponsor Django | Django'  ·  lang: 'en'
- description: 'Find your way to support Django: sponsor a Fellow, become a corporate member, or reach developers with a website banner.'
- landmarks: {"header": 1, "nav": 1, "main": 1, "footer": 1, "aside": 2, "section": 5, "article": 6, "form": 1}
- headings: 19 (h1: 1) levels=[1, 2, 3, 3, 3, 3, 3, 3, 3, 2, 3, 3, 2, 2, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=hero heading='h1: Your business runs on Django. Help Django thrive.' text=811 links=7
  - section 1 `section` role=content heading='h2: A partnership for every stage.' text=2062 links=18
  - section 2 `section` role=hero heading='h2: Be seen where Django developers work.' text=527 links=3
  - section 3 `section` role=content heading='h2: A stronger framework starts with its people.' text=263 links=3
  - section 4 `a` role=content heading='' text=11 links=0
- form `GET https://docs.djangoproject.com/en/6.1/search/` (3 controls): input[search]=Search, input[hidden]=category, button[submit]=(unlabelled)
- palette: rgb(12, 60, 38)×164, rgb(241, 255, 247)×55, rgb(32, 170, 118)×33, rgb(43, 140, 103)×25, rgb(12, 75, 51)×5, rgb(68, 183, 139)×5
- fonts: Roboto, Corbel, Avenir, "Lucida Grande", "Lucida Sans", sans-serif×273
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 10
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/corporate_django/inspection/www.djangoproject.com-sponsor-d1.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: styles.media_queries (inaccessible) — no same-origin stylesheet rules are readable (CSSOM may be blocked)

## Skipped
- by reason: cross_origin×90, depth×64, nofollow×9, page_limit×5, binary×1
- [cross_origin] `https://docs.djangoproject.com/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://github.com/django/django` — https://github.com is outside https://www.djangoproject.com
- [cross_origin] `https://code.djangoproject.com/` — https://code.djangoproject.com is outside https://www.djangoproject.com
- [page_limit] `https://www.djangoproject.com/start/` — max_pages 8 reached
- [cross_origin] `https://forum.djangoproject.com/` — https://forum.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://chat.djangoproject.com/` — https://chat.djangoproject.com is outside https://www.djangoproject.com
- [page_limit] `https://www.djangoproject.com/weblog/2026/dec/01/welcome-our-executive-director/` — max_pages 8 reached
- [page_limit] `https://www.djangoproject.com/weblog/2026/nov/15/2027-dsf-board-nominations/` — max_pages 8 reached
- [page_limit] `https://www.djangoproject.com/weblog/2026/nov/20/dsf-member-of-the-month-johannes-maron/` — max_pages 8 reached
- [cross_origin] `https://docs.djangoproject.com/en/stable/intro/install/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/stable/intro/tutorial01/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/stable/topics/db/models/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/stable/intro/tutorial02/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/stable/topics/templates/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/stable/topics/i18n/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://dashboard.djangoproject.com/` — https://dashboard.djangoproject.com is outside https://www.djangoproject.com
- [page_limit] `https://www.djangoproject.com/contact/foundation/` — max_pages 8 reached
- [cross_origin] `https://docs.djangoproject.com/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://github.com/django/django` — https://github.com is outside https://www.djangoproject.com
- [cross_origin] `https://code.djangoproject.com/` — https://code.djangoproject.com is outside https://www.djangoproject.com
- [depth] `https://www.djangoproject.com/start/` — depth 2 exceeds max_depth 1
- [cross_origin] `https://docs.djangoproject.com/en/stable/intro/overview/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/stable/topics/security/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/stable/faq/general/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://disqus.com/` — https://disqus.com is outside https://www.djangoproject.com
- [cross_origin] `https://www.instagram.com/` — https://www.instagram.com is outside https://www.djangoproject.com
- [cross_origin] `https://www.knightfoundation.org/` — https://www.knightfoundation.org is outside https://www.djangoproject.com
- [cross_origin] `https://www.macfound.org/` — https://www.macfound.org is outside https://www.djangoproject.com
- [cross_origin] `https://www.mozilla.org/` — https://www.mozilla.org is outside https://www.djangoproject.com
- [cross_origin] `http://www.nationalgeographic.com/` — http://www.nationalgeographic.com is outside https://www.djangoproject.com
- [cross_origin] `https://okfn.org/` — https://okfn.org is outside https://www.djangoproject.com
- [cross_origin] `https://www.pinterest.com/` — https://www.pinterest.com is outside https://www.djangoproject.com
- [cross_origin] `https://www.openstack.org/` — https://www.openstack.org is outside https://www.djangoproject.com
- [depth] `https://www.djangoproject.com/foundation/teams/` — depth 2 exceeds max_depth 1
- [depth] `https://www.djangoproject.com/conduct/` — depth 2 exceeds max_depth 1
- [depth] `https://www.djangoproject.com/diversity/` — depth 2 exceeds max_depth 1
- [cross_origin] `https://docs.djangoproject.com/en/dev/internals/contributing/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/dev/internals/contributing/bugs-and-features/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [cross_origin] `https://docs.djangoproject.com/en/dev/internals/security/` — https://docs.djangoproject.com is outside https://www.djangoproject.com
- [depth] `https://www.djangoproject.com/foundation/individual-members/` — depth 2 exceeds max_depth 1

## Evidence integrity
- every observed fact carries evidence; no inferred fact is missing a confidence
