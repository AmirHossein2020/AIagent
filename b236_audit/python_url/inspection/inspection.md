# Inspection: https://www.python.org/

- requested: `https://www.python.org/`
- entry: `https://www.python.org/`
- origin: `https://www.python.org`
- started: 2026-12-01T11:55:50+00:00  ·  finished: 2026-12-01T11:56:44+00:00
- duration: 53.97 s
- pages: 8 inspected, 0 failed, 168 skipped  ·  blocked requests: 0
- evidence: 99 observed facts, 98 inferred, 8 unknown  ·  evidence-per-observed-claim: 1.0
- limits hit: pages

## Robots and limits
- robots.txt: status 200, allow_all=False, disallow_all=False, crawl_delay=0.0
- limits: pages<=8, depth<=1, deadline=180.0 s, delay=1.0 s

## Pages
| status | depth | url | sections | headings | forms | tables | images | links | time | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | `https://www.python.org/` | 5 | 21 | 1 | 1 | 1 | 230 | 14.89s | ok |
| 200 | 1 | `https://www.python.org/psf-landing/` | 5 | 11 | 1 | 0 | 1 | 159 | 7.23s | ok |
| 200 | 1 | `https://www.python.org/jobs/` | 5 | 24 | 1 | 0 | 12 | 259 | 3.88s | ok |
| 200 | 1 | `https://www.python.org/community/` | 5 | 17 | 1 | 0 | 1 | 185 | 3.22s | ok |
| 200 | 1 | `https://www.python.org/community/irc/` | 5 | 11 | 1 | 0 | 1 | 173 | 3.09s | ok |
| 200 | 1 | `https://www.python.org/accounts/login/` | 5 | 9 | 2 | 0 | 1 | 172 | 2.78s | ok |
| 200 | 1 | `https://www.python.org/accounts/signup/` | 5 | 9 | 2 | 0 | 1 | 171 | 2.84s | ok |
| 200 | 1 | `https://www.python.org/about/` | 5 | 8 | 1 | 0 | 1 | 194 | 6.84s | ok |

### https://www.python.org/
- title: 'Welcome to Python.org'  ·  lang: 'en'
- description: 'The official home of the Python Programming Language'
- landmarks: {"header": 1, "nav": 2, "main": 0, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 21 (h1: 5) levels=[4, 3, 4, 4, 4, 4, 4, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='' text=165 links=0
  - section 1 `div` role=content heading='' text=51 links=9
  - section 2 `header` role=header heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.' text=662 links=93
  - section 3 `div` role=content heading='h2: Get Started' text=2120 links=54
  - section 4 `footer` role=footer heading='' text=1015 links=74
- form `GET https://www.python.org/search/` (2 controls): input[search]=Search This Site, button[submit]=Submit this Search
- table `div:nth-of-type(3) > div > section > div:nth-of-type(3) > div:nth-of-type(1) > div > div > table` rows=1 columns=[] sample=['A Startup Healthcare Tech Firm Is Now Poised for the Future ']
- images: 1 on the page, 1 sampled, 0 without an alt attribute
  - `https://www.python.org/static/img/python-logo.png` alt='python™' natural=[580, 164]
- palette: rgb(102, 102, 102)×186, rgb(68, 68, 68)×145, rgba(51, 51, 51, 0.9)×52, rgb(230, 232, 234)×48, rgb(187, 187, 187)×31, rgb(55, 118, 171)×30
- fonts: SourceSansProRegular, Arial, sans-serif×501, Flux-Bold, SourceSansProBold, Arial, sans-serif×13, Flux-Regular, SourceSansProRegular, Arial, sans-serif×11
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 93
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-d0.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>

### https://www.python.org/psf-landing/
- title: 'Python Software Foundation'  ·  lang: 'en'
- description: 'The official home of the Python Programming Language'
- landmarks: {"header": 1, "nav": 2, "main": 0, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 11 (h1: 5) levels=[1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='' text=165 links=0
  - section 1 `div` role=content heading='' text=51 links=9
  - section 2 `header` role=header heading='h1: The Python Software Foundation is the charitable organization behind the Python programming language.' text=237 links=56
  - section 3 `div` role=content heading='h1: We support the Python Community through...' text=1849 links=20
  - section 4 `footer` role=footer heading='' text=1015 links=74
- form `GET https://www.python.org/search/` (2 controls): input[search]=Search This Site, button[submit]=Submit this Search
- images: 1 on the page, 1 sampled, 0 without an alt attribute
  - `https://www.python.org/static/img/psf-logo.png` alt='Python Software Foundation' natural=[668, 164]
- palette: rgb(102, 102, 102)×136, rgb(68, 68, 68)×105, rgba(51, 51, 51, 0.9)×33, rgb(187, 187, 187)×31, rgb(55, 118, 171)×25, rgb(230, 232, 234)×10
- fonts: SourceSansProRegular, Arial, sans-serif×353, Flux-Bold, SourceSansProBold, Arial, sans-serif×12, Flux-Regular, SourceSansProRegular, Arial, sans-serif×6
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 53
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-psf-d1.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>

### https://www.python.org/jobs/
- title: 'Python Job Board | Python.org'  ·  lang: 'en'
- description: 'The official home of the Python Programming Language'
- landmarks: {"header": 1, "nav": 2, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 0, "form": 1}
- headings: 24 (h1: 1) levels=[2, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='' text=165 links=0
  - section 1 `div` role=content heading='' text=51 links=9
  - section 2 `header` role=header heading='h2: Get exploring!' text=130 links=53
  - section 3 `div` role=content heading='h2: NEW Software Developer Intern (Python / Full-Stack) Nestack Technologies Pvt Ltd Hyderabad, Telangana, India' text=3869 links=123
  - section 4 `footer` role=footer heading='' text=1015 links=74
- form `GET https://www.python.org/search/` (2 controls): input[search]=Search This Site, button[submit]=Submit this Search
- images: 18 on the page, 12 sampled, 0 without an alt attribute
  - `https://www.python.org/static/img/python-logo.png` alt='python™' natural=[580, 164]
  - `https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/cache/96/` alt='Google logo' natural=[0, 0]
  - `https://s3.dualstack.us-east-2.amazonaws.com/pythondotorg-assets/media/cache/8e/` alt='Sentry logo' natural=[0, 0]
- palette: rgb(102, 102, 102)×133, rgb(68, 68, 68)×119, rgb(55, 118, 171)×113, rgba(51, 51, 51, 0.9)×33, rgb(187, 187, 187)×31, rgb(153, 153, 153)×28
- fonts: SourceSansProRegular, Arial, sans-serif×414, Flux-Regular, SourceSansProRegular, Arial, sans-serif×60, Flux-Bold, SourceSansProBold, Arial, sans-serif×12
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 49
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-jobs-d1.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>

### https://www.python.org/community/
- title: 'Our Community | Python.org'  ·  lang: 'en'
- description: 'The official home of the Python Programming Language'
- landmarks: {"header": 1, "nav": 2, "main": 0, "footer": 2, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 17 (h1: 1) levels=[4, 3, 4, 4, 4, 4, 4, 1, 2, 2, 2, 2, 2, 2, 2, 2, 4]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='' text=165 links=0
  - section 1 `div` role=content heading='' text=51 links=9
  - section 2 `header` role=header heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.' text=452 links=89
  - section 3 `div` role=content heading='h2: Getting Started' text=1574 links=13
  - section 4 `footer` role=footer heading='' text=1015 links=74
- form `GET https://www.python.org/search/` (2 controls): input[search]=Search This Site, button[submit]=Submit this Search
- images: 1 on the page, 1 sampled, 0 without an alt attribute
  - `https://www.python.org/static/img/python-logo.png` alt='python™' natural=[580, 164]
- palette: rgb(102, 102, 102)×156, rgb(68, 68, 68)×103, rgba(51, 51, 51, 0.9)×52, rgb(187, 187, 187)×31, rgb(55, 118, 171)×29, rgb(230, 232, 234)×10
- fonts: SourceSansProRegular, Arial, sans-serif×398, Flux-Bold, SourceSansProBold, Arial, sans-serif×13, SourceSansProBold, Arial, sans-serif×10
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 83
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-community-d1.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>

### https://www.python.org/community/irc/
- title: 'Internet Relay Chat | Python.org'  ·  lang: 'en'
- description: 'The official home of the Python Programming Language'
- landmarks: {"header": 2, "nav": 2, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 1, "form": 1}
- headings: 11 (h1: 3) levels=[4, 3, 4, 4, 4, 4, 4, 1, 1, 1, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='' text=165 links=0
  - section 1 `div` role=content heading='' text=51 links=9
  - section 2 `header` role=header heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.' text=104 links=86
  - section 3 `div` role=content heading='h1: Internet Relay Chat' text=1549 links=4
  - section 4 `footer` role=footer heading='' text=1015 links=74
- form `GET https://www.python.org/search/` (2 controls): input[search]=Search This Site, button[submit]=Submit this Search
- images: 1 on the page, 1 sampled, 0 without an alt attribute
  - `https://www.python.org/static/img/python-logo.png` alt='python™' natural=[580, 164]
- palette: rgb(102, 102, 102)×158, rgb(68, 68, 68)×87, rgba(51, 51, 51, 0.9)×52, rgb(187, 187, 187)×31, rgb(55, 118, 171)×23, rgb(153, 153, 153)×9
- fonts: SourceSansProRegular, Arial, sans-serif×383, Flux-Bold, SourceSansProBold, Arial, sans-serif×13, SourceSansProBold, Arial, sans-serif×8
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 83
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-community-irc-d1.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>

### https://www.python.org/accounts/login/
- title: 'Sign In to Python.org'  ·  lang: 'en'
- description: 'The official home of the Python Programming Language'
- landmarks: {"header": 1, "nav": 2, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 0, "form": 2}
- headings: 9 (h1: 1) levels=[4, 3, 4, 4, 4, 4, 4, 1, 2]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='' text=165 links=0
  - section 1 `div` role=content heading='' text=51 links=9
  - section 2 `header` role=header heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.' text=104 links=86
  - section 3 `div` role=content heading='h1: Sign In' text=149 links=3
  - section 4 `footer` role=footer heading='' text=1015 links=74
- form `GET https://www.python.org/search/` (2 controls): input[search]=Search This Site, button[submit]=Submit this Search
- form `POST https://www.python.org/accounts/login/` (5 controls): input[hidden]=DBXymwfVKHvHZt8kDC3yKPNIyYkHmsy0pZyapguodOjBfZYLfH3Xkh5R920d3PjV, input[text]*=Login:, input[password]*=Password:, input[checkbox]=Remember Me:, button[submit]=(unlabelled)
- images: 1 on the page, 1 sampled, 0 without an alt attribute
  - `https://www.python.org/static/img/python-logo.png` alt='python™' natural=[580, 164]
- palette: rgb(102, 102, 102)×156, rgb(68, 68, 68)×83, rgba(51, 51, 51, 0.9)×52, rgb(187, 187, 187)×31, rgb(55, 118, 171)×18, rgb(153, 153, 153)×13
- fonts: SourceSansProRegular, Arial, sans-serif×378, Flux-Bold, SourceSansProBold, Arial, sans-serif×13, SourceSansProBold, Arial, sans-serif×6
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 83
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-accounts-login-d1.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>

### https://www.python.org/accounts/signup/
- title: 'Signup for Python.org'  ·  lang: 'en'
- description: 'The official home of the Python Programming Language'
- landmarks: {"header": 1, "nav": 2, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 0, "form": 2}
- headings: 9 (h1: 1) levels=[4, 3, 4, 4, 4, 4, 4, 1, 2]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='' text=165 links=0
  - section 1 `div` role=content heading='' text=51 links=9
  - section 2 `header` role=header heading='h4: Python is a programming language that lets you work more quickly and integrate your systems more effectively.' text=104 links=86
  - section 3 `div` role=content heading='h1: Sign Up' text=262 links=2
  - section 4 `footer` role=footer heading='' text=1015 links=74
- form `GET https://www.python.org/search/` (2 controls): input[search]=Search This Site, button[submit]=Submit this Search
- form `POST https://www.python.org/accounts/signup/` (7 controls): input[hidden]=KrxOvzhCjGVehoLDCiV2qPDQOSi84RVBmTyAsteXi2OHd254j1xX8J39nGV9hWP0, input[email]*=Email:, input[text]*=Username:, input[password]*=Password:, input[password]*=Password (again):, input[text]=leave this field blank to prove your humanity, button[submit]=(unlabelled)
- images: 1 on the page, 1 sampled, 0 without an alt attribute
  - `https://www.python.org/static/img/python-logo.png` alt='python™' natural=[580, 164]
- palette: rgb(102, 102, 102)×156, rgb(68, 68, 68)×89, rgba(51, 51, 51, 0.9)×52, rgb(187, 187, 187)×31, rgb(55, 118, 171)×18, rgb(153, 153, 153)×15
- fonts: SourceSansProRegular, Arial, sans-serif×385, Flux-Bold, SourceSansProBold, Arial, sans-serif×13, SourceSansProBold, Arial, sans-serif×6
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 83
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-accounts-signup-d1.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>

### https://www.python.org/about/
- title: 'About Python™ | Python.org'  ·  lang: 'en'
- description: 'The official home of the Python Programming Language'
- landmarks: {"header": 1, "nav": 2, "main": 0, "footer": 1, "aside": 0, "section": 1, "article": 0, "form": 1}
- headings: 8 (h1: 1) levels=[1, 2, 2, 2, 2, 2, 2, 2]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `div` role=content heading='' text=165 links=0
  - section 1 `div` role=content heading='' text=51 links=9
  - section 2 `header` role=header heading='h1: Python is powerful... and fast; plays well with others; runs everywhere; is friendly & easy to learn; is Open.' text=303 links=74
  - section 3 `div` role=content heading='h2: Getting Started' text=2226 links=37
  - section 4 `footer` role=footer heading='' text=1015 links=74
- form `GET https://www.python.org/search/` (2 controls): input[search]=Search This Site, button[submit]=Submit this Search
- images: 1 on the page, 1 sampled, 0 without an alt attribute
  - `https://www.python.org/static/img/python-logo.png` alt='python™' natural=[580, 164]
- palette: rgb(102, 102, 102)×133, rgb(68, 68, 68)×123, rgba(51, 51, 51, 0.9)×52, rgb(55, 118, 171)×40, rgb(187, 187, 187)×31, rgb(153, 153, 153)×11
- fonts: SourceSansProRegular, Arial, sans-serif×410, Flux-Bold, SourceSansProBold, Arial, sans-serif×12, Flux-Regular, SourceSansProRegular, Arial, sans-serif×8
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 73
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b236_audit/python_url/inspection/www.python.org-about-d1.png`
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>

## Skipped
- by reason: depth×101, cross_origin×54, page_limit×13
- [cross_origin] `https://docs.python.org/` — https://docs.python.org is outside https://www.python.org
- [cross_origin] `https://pypi.org/` — https://pypi.org is outside https://www.python.org
- [cross_origin] `https://donate.python.org/` — https://donate.python.org is outside https://www.python.org
- [cross_origin] `https://www.linkedin.com/company/python-software-foundation/` — https://www.linkedin.com is outside https://www.python.org
- [cross_origin] `https://fosstodon.org/@ThePSF` — https://fosstodon.org is outside https://www.python.org
- [cross_origin] `https://twitter.com/ThePSF` — https://twitter.com is outside https://www.python.org
- [page_limit] `https://www.python.org/about/apps/` — max_pages 8 reached
- [page_limit] `https://www.python.org/about/quotes/` — max_pages 8 reached
- [page_limit] `https://www.python.org/about/gettingstarted/` — max_pages 8 reached
- [page_limit] `https://www.python.org/about/help/` — max_pages 8 reached
- [page_limit] `https://www.python.org/about` — max_pages 8 reached
- [page_limit] `https://www.python.org/downloads/` — max_pages 8 reached
- [page_limit] `https://www.python.org/downloads/source/` — max_pages 8 reached
- [page_limit] `https://www.python.org/downloads/windows/` — max_pages 8 reached
- [page_limit] `https://www.python.org/downloads/macos/` — max_pages 8 reached
- [page_limit] `https://www.python.org/downloads/android/` — max_pages 8 reached
- [page_limit] `https://www.python.org/downloads/ios/` — max_pages 8 reached
- [page_limit] `https://www.python.org/download/other/` — max_pages 8 reached
- [cross_origin] `https://docs.python.org/3/license.html` — https://docs.python.org is outside https://www.python.org
- [page_limit] `https://www.python.org/download/alternatives` — max_pages 8 reached
- [depth] `https://www.python.org/psf-landing/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf-landing/` — depth 2 exceeds max_depth 1
- [cross_origin] `https://docs.python.org/` — https://docs.python.org is outside https://www.python.org
- [cross_origin] `https://pypi.org/` — https://pypi.org is outside https://www.python.org
- [depth] `https://www.python.org/psf-landing/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf-landing/` — depth 2 exceeds max_depth 1
- [cross_origin] `https://donate.python.org/` — https://donate.python.org is outside https://www.python.org
- [depth] `https://www.python.org/psf-landing/` — depth 2 exceeds max_depth 1
- [cross_origin] `https://www.linkedin.com/company/python-software-foundation/` — https://www.linkedin.com is outside https://www.python.org
- [cross_origin] `https://fosstodon.org/@ThePSF` — https://fosstodon.org is outside https://www.python.org
- [cross_origin] `https://twitter.com/ThePSF` — https://twitter.com is outside https://www.python.org
- [depth] `https://www.python.org/psf/about/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf/mission/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf/board/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf/strategy/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf/records/staff/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf/annual-report/2024/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf/fiscal-sponsorees/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf/records/` — depth 2 exceeds max_depth 1
- [depth] `https://www.python.org/psf/about/legal-and-policies/` — depth 2 exceeds max_depth 1

## Evidence integrity
- every observed fact carries evidence; no inferred fact is missing a confidence
