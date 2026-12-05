# Inspection: https://books.toscrape.com/

- requested: `https://books.toscrape.com/`
- entry: `https://books.toscrape.com/`
- origin: `https://books.toscrape.com`
- started: 2026-12-02T07:14:31+00:00  ·  finished: 2026-12-02T07:15:25+00:00
- duration: 54.08 s
- pages: 8 inspected, 0 failed, 251 skipped  ·  blocked requests: 0
- evidence: 88 observed facts, 72 inferred, 16 unknown  ·  evidence-per-observed-claim: 1.0
- limits hit: pages

## Robots and limits
- robots.txt: status 404, allow_all=True, disallow_all=False, crawl_delay=0.0
- limits: pages<=8, depth<=1, deadline=180.0 s, delay=1.0 s

## Pages
| status | depth | url | sections | headings | forms | tables | images | links | time | result |
|---|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | `https://books.toscrape.com/` | 3 | 21 | 6 | 0 | 12 | 94 | 3.98s | ok |
| 200 | 1 | `https://books.toscrape.com/index.html` | 3 | 21 | 6 | 0 | 12 | 94 | 3.88s | ok |
| 200 | 1 | `https://books.toscrape.com/catalogue/category/books_1/index.html` | 3 | 21 | 6 | 0 | 12 | 94 | 9.23s | ok |
| 200 | 1 | `https://books.toscrape.com/catalogue/category/books/travel_2/index.html` | 3 | 12 | 6 | 0 | 11 | 76 | 5.03s | ok |
| 200 | 1 | `https://books.toscrape.com/catalogue/category/books/mystery_3/index.html` | 3 | 21 | 6 | 0 | 12 | 95 | 4.7s | ok |
| 200 | 1 | `https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html` | 3 | 21 | 6 | 0 | 12 | 95 | 5.38s | ok |
| 200 | 1 | `https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html` | 3 | 21 | 6 | 0 | 12 | 95 | 6.28s | ok |
| 200 | 1 | `https://books.toscrape.com/catalogue/category/books/classics_6/index.html` | 3 | 20 | 6 | 0 | 12 | 92 | 4.28s | ok |

### https://books.toscrape.com/
- title: 'All products | Books to Scrape - Sandbox'  ·  lang: 'en-us'
- landmarks: {"header": 1, "nav": 0, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 20, "form": 21}
- headings: 21 (h1: 1) levels=[1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='' text=38 links=1
  - section 1 `div` role=content heading='h1: All products' text=1770 links=93
  - section 2 `footer` role=footer heading='' text=0 links=0
- form `GET https://books.toscrape.com/` (0 controls): 
- form `GET https://books.toscrape.com/` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/` (1 controls): button[submit]=(unlabelled)
- images: 20 on the page, 12 sampled, 0 without an alt attribute
  - `https://books.toscrape.com/media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jp` alt='A Light in the Attic' natural=[125, 155]
  - `https://books.toscrape.com/media/cache/26/0c/260c6ae16bce31c8f8c95daddd9f4a1c.jp` alt='Tipping the Velvet' natural=[99, 155]
  - `https://books.toscrape.com/media/cache/3e/ef/3eef99c9d9adef34639f510662022830.jp` alt='Soumission' natural=[101, 155]
- palette: rgb(51, 51, 51)×196, rgb(66, 139, 202)×114, rgb(92, 184, 92)×40, rgb(255, 255, 255)×22, rgb(203, 203, 203)×20, rgb(238, 238, 238)×1
- fonts: "Helvetica Neue", Helvetica, Arial, sans-serif×372
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 0
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/store_books/inspection/books.toscrape.com-d0.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>
- console: 1 message(s), first: error: Mixed Content: The page at 'https://books.toscrape.com/' was loaded over HTTPS, but requested an insecure script 
- failed requests: 1, first: script http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js: mixed-content

### https://books.toscrape.com/index.html
- title: 'All products | Books to Scrape - Sandbox'  ·  lang: 'en-us'
- landmarks: {"header": 1, "nav": 0, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 20, "form": 21}
- headings: 21 (h1: 1) levels=[1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='' text=38 links=1
  - section 1 `div` role=content heading='h1: All products' text=1770 links=93
  - section 2 `footer` role=footer heading='' text=0 links=0
- form `GET https://books.toscrape.com/index.html` (0 controls): 
- form `GET https://books.toscrape.com/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/index.html` (1 controls): button[submit]=(unlabelled)
- images: 20 on the page, 12 sampled, 0 without an alt attribute
  - `https://books.toscrape.com/media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jp` alt='A Light in the Attic' natural=[125, 155]
  - `https://books.toscrape.com/media/cache/26/0c/260c6ae16bce31c8f8c95daddd9f4a1c.jp` alt='Tipping the Velvet' natural=[99, 155]
  - `https://books.toscrape.com/media/cache/3e/ef/3eef99c9d9adef34639f510662022830.jp` alt='Soumission' natural=[101, 155]
- palette: rgb(51, 51, 51)×196, rgb(66, 139, 202)×114, rgb(92, 184, 92)×40, rgb(255, 255, 255)×22, rgb(203, 203, 203)×20, rgb(238, 238, 238)×1
- fonts: "Helvetica Neue", Helvetica, Arial, sans-serif×372
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 0
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/store_books/inspection/books.toscrape.com-index.html-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>
- console: 1 message(s), first: error: Mixed Content: The page at 'https://books.toscrape.com/index.html' was loaded over HTTPS, but requested an insecu
- failed requests: 1, first: script http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js: mixed-content

### https://books.toscrape.com/catalogue/category/books_1/index.html
- title: 'Books | Books to Scrape - Sandbox'  ·  lang: 'en-us'
- landmarks: {"header": 1, "nav": 0, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 20, "form": 21}
- headings: 21 (h1: 1) levels=[1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='' text=38 links=1
  - section 1 `div` role=content heading='h1: Books' text=1756 links=93
  - section 2 `footer` role=footer heading='' text=0 links=0
- form `GET https://books.toscrape.com/catalogue/category/books_1/index.html` (0 controls): 
- form `GET https://books.toscrape.com/catalogue/category/books_1/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books_1/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books_1/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books_1/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books_1/index.html` (1 controls): button[submit]=(unlabelled)
- images: 20 on the page, 12 sampled, 0 without an alt attribute
  - `https://books.toscrape.com/media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jp` alt='A Light in the Attic' natural=[125, 155]
  - `https://books.toscrape.com/media/cache/26/0c/260c6ae16bce31c8f8c95daddd9f4a1c.jp` alt='Tipping the Velvet' natural=[99, 155]
  - `https://books.toscrape.com/media/cache/3e/ef/3eef99c9d9adef34639f510662022830.jp` alt='Soumission' natural=[101, 155]
- palette: rgb(51, 51, 51)×196, rgb(66, 139, 202)×114, rgb(92, 184, 92)×40, rgb(255, 255, 255)×22, rgb(203, 203, 203)×20, rgb(238, 238, 238)×1
- fonts: "Helvetica Neue", Helvetica, Arial, sans-serif×372
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 0
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/store_books/inspection/books.toscrape.com-catalogue-category-bo-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>
- console: 1 message(s), first: error: Mixed Content: The page at 'https://books.toscrape.com/catalogue/category/books_1/index.html' was loaded over HTT
- failed requests: 1, first: script http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js: mixed-content

### https://books.toscrape.com/catalogue/category/books/travel_2/index.html
- title: 'Travel | Books to Scrape - Sandbox'  ·  lang: 'en-us'
- landmarks: {"header": 1, "nav": 0, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 11, "form": 12}
- headings: 12 (h1: 1) levels=[1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='' text=38 links=1
  - section 1 `div` role=content heading='h1: Travel' text=1300 links=75
  - section 2 `footer` role=footer heading='' text=0 links=0
- form `GET https://books.toscrape.com/catalogue/category/books/travel_2/index.html` (0 controls): 
- form `GET https://books.toscrape.com/catalogue/category/books/travel_2/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/travel_2/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/travel_2/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/travel_2/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/travel_2/index.html` (1 controls): button[submit]=(unlabelled)
- images: 11 on the page, 11 sampled, 0 without an alt attribute
  - `https://books.toscrape.com/media/cache/27/a5/27a53d0bb95bdd88288eaf66c9230d7e.jp` alt="It's Only the Himalayas" natural=[106, 155]
  - `https://books.toscrape.com/media/cache/57/77/57770cac1628f4407636635f4b85e88c.jp` alt='Full Moon over Noah’s Ark: An Odyssey to Mount Ararat and Beyond' natural=[103, 154]
  - `https://books.toscrape.com/media/cache/9a/7e/9a7e63f12829df4b43b31d110bf3dc2e.jp` alt='See America: A Celebration of Our National Parks & Treasured Sites' natural=[103, 155]
- palette: rgb(51, 51, 51)×140, rgb(66, 139, 202)×87, rgb(92, 184, 92)×22, rgb(255, 255, 255)×12, rgb(203, 203, 203)×11, rgb(238, 238, 238)×1
- fonts: "Helvetica Neue", Helvetica, Arial, sans-serif×262
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 0
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/store_books/inspection/books.toscrape.com-catalogue-category-bo-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>
- console: 1 message(s), first: error: Mixed Content: The page at 'https://books.toscrape.com/catalogue/category/books/travel_2/index.html' was loaded o
- failed requests: 1, first: script http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js: mixed-content

### https://books.toscrape.com/catalogue/category/books/mystery_3/index.html
- title: 'Mystery | Books to Scrape - Sandbox'  ·  lang: 'en-us'
- landmarks: {"header": 1, "nav": 0, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 20, "form": 21}
- headings: 21 (h1: 1) levels=[1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='' text=38 links=1
  - section 1 `div` role=content heading='h1: Mystery' text=1790 links=94
  - section 2 `footer` role=footer heading='' text=0 links=0
- form `GET https://books.toscrape.com/catalogue/category/books/mystery_3/index.html` (0 controls): 
- form `GET https://books.toscrape.com/catalogue/category/books/mystery_3/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/mystery_3/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/mystery_3/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/mystery_3/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/mystery_3/index.html` (1 controls): button[submit]=(unlabelled)
- images: 20 on the page, 12 sampled, 0 without an alt attribute
  - `https://books.toscrape.com/media/cache/32/51/3251cf3a3412f53f339e42cac2134093.jp` alt='Sharp Objects' natural=[116, 155]
  - `https://books.toscrape.com/media/cache/23/85/238570a1c284e730dbc737a7e631ae2b.jp` alt='In a Dark, Dark Wood' natural=[101, 155]
  - `https://books.toscrape.com/media/cache/89/b8/89b850edb01851a91f64ba114b96acb6.jp` alt='The Past Never Ends' natural=[100, 155]
- palette: rgb(51, 51, 51)×197, rgb(66, 139, 202)×115, rgb(92, 184, 92)×40, rgb(255, 255, 255)×22, rgb(203, 203, 203)×20, rgb(238, 238, 238)×1
- fonts: "Helvetica Neue", Helvetica, Arial, sans-serif×374
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 0
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/store_books/inspection/books.toscrape.com-catalogue-category-bo-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>
- console: 1 message(s), first: error: Mixed Content: The page at 'https://books.toscrape.com/catalogue/category/books/mystery_3/index.html' was loaded 
- failed requests: 1, first: script http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js: mixed-content

### https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html
- title: 'Historical Fiction | Books to Scrape - Sandbox'  ·  lang: 'en-us'
- landmarks: {"header": 1, "nav": 0, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 20, "form": 21}
- headings: 21 (h1: 1) levels=[1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='' text=38 links=1
  - section 1 `div` role=content heading='h1: Historical Fiction' text=1803 links=94
  - section 2 `footer` role=footer heading='' text=0 links=0
- form `GET https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html` (0 controls): 
- form `GET https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html` (1 controls): button[submit]=(unlabelled)
- images: 20 on the page, 12 sampled, 0 without an alt attribute
  - `https://books.toscrape.com/media/cache/26/0c/260c6ae16bce31c8f8c95daddd9f4a1c.jp` alt='Tipping the Velvet' natural=[99, 155]
  - `https://books.toscrape.com/media/cache/d6/58/d658a1485b130ff26ca5fb0d5975ed2e.jp` alt='Forever and Forever: The Courtship of Henry Longfellow and Fanny Appleton' natural=[103, 155]
  - `https://books.toscrape.com/media/cache/82/96/8296f92b70fb1dafefecda92c1d51941.jp` alt='A Flight of Arrows (The Pathfinders #2)' natural=[103, 154]
- palette: rgb(51, 51, 51)×197, rgb(66, 139, 202)×115, rgb(92, 184, 92)×40, rgb(255, 255, 255)×22, rgb(203, 203, 203)×20, rgb(238, 238, 238)×1
- fonts: "Helvetica Neue", Helvetica, Arial, sans-serif×374
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 0
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/store_books/inspection/books.toscrape.com-catalogue-category-bo-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>
- console: 1 message(s), first: error: Mixed Content: The page at 'https://books.toscrape.com/catalogue/category/books/historical-fiction_4/index.html' 
- failed requests: 1, first: script http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js: mixed-content

### https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html
- title: 'Sequential Art | Books to Scrape - Sandbox'  ·  lang: 'en-us'
- landmarks: {"header": 1, "nav": 0, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 20, "form": 21}
- headings: 21 (h1: 1) levels=[1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='' text=38 links=1
  - section 1 `div` role=content heading='h1: Sequential Art' text=1861 links=94
  - section 2 `footer` role=footer heading='' text=0 links=0
- form `GET https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html` (0 controls): 
- form `GET https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html` (1 controls): button[submit]=(unlabelled)
- images: 20 on the page, 12 sampled, 0 without an alt attribute
  - `https://books.toscrape.com/media/cache/94/b1/94b1b8b244bce9677c2f29ccc890d4d2.jp` alt="Scott Pilgrim's Precious Little Life (Scott Pilgrim #1)" natural=[103, 154]
  - `https://books.toscrape.com/media/cache/36/df/36df4caaf1420b1183a8235355d39e69.jp` alt='Tsubasa: WoRLD CHRoNiCLE 2 (Tsubasa WoRLD CHRoNiCLE #2)' natural=[103, 154]
  - `https://books.toscrape.com/media/cache/c4/dd/c4ddd9ced89966b0602ec85e00cd5b61.jp` alt='This One Summer' natural=[109, 155]
- palette: rgb(51, 51, 51)×197, rgb(66, 139, 202)×115, rgb(92, 184, 92)×40, rgb(255, 255, 255)×22, rgb(203, 203, 203)×20, rgb(238, 238, 238)×1
- fonts: "Helvetica Neue", Helvetica, Arial, sans-serif×374
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 0
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/store_books/inspection/books.toscrape.com-catalogue-category-bo-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>
- console: 1 message(s), first: error: Mixed Content: The page at 'https://books.toscrape.com/catalogue/category/books/sequential-art_5/index.html' was 
- failed requests: 1, first: script http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js: mixed-content

### https://books.toscrape.com/catalogue/category/books/classics_6/index.html
- title: 'Classics | Books to Scrape - Sandbox'  ·  lang: 'en-us'
- landmarks: {"header": 1, "nav": 0, "main": 0, "footer": 1, "aside": 1, "section": 1, "article": 19, "form": 20}
- headings: 20 (h1: 1) levels=[1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
- rendering: server_rendered (inferred, 0.6)
  - section 0 `header` role=header heading='' text=38 links=1
  - section 1 `div` role=content heading='h1: Classics' text=1636 links=91
  - section 2 `footer` role=footer heading='' text=0 links=0
- form `GET https://books.toscrape.com/catalogue/category/books/classics_6/index.html` (0 controls): 
- form `GET https://books.toscrape.com/catalogue/category/books/classics_6/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/classics_6/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/classics_6/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/classics_6/index.html` (1 controls): button[submit]=(unlabelled)
- form `GET https://books.toscrape.com/catalogue/category/books/classics_6/index.html` (1 controls): button[submit]=(unlabelled)
- images: 19 on the page, 12 sampled, 0 without an alt attribute
  - `https://books.toscrape.com/media/cache/c5/46/c5465a06182ed6ebfa40d049258a2f58.jp` alt='The Secret Garden' natural=[101, 155]
  - `https://books.toscrape.com/media/cache/4a/1b/4a1b6e9c1af75db0dc34ae63344f6883.jp` alt='The Metamorphosis' natural=[94, 154]
  - `https://books.toscrape.com/media/cache/45/bb/45bb59d19eb3aa868293d44809078418.jp` alt="The Pilgrim's Progress" natural=[97, 155]
- palette: rgb(51, 51, 51)×188, rgb(66, 139, 202)×111, rgb(92, 184, 92)×38, rgb(255, 255, 255)×20, rgb(203, 203, 203)×19, rgb(238, 238, 238)×1
- fonts: "Helvetica Neue", Helvetica, Arial, sans-serif×358
- viewport [1280, 900]: overflow=False (scroll 1280 / client 1280)
- viewport [390, 844]: overflow=False (scroll 390 / client 390), hidden links 0
- screenshot: `C:/Users/Lenovo/tutorial/Python/Python_app/AIagent/b24_audit/store_books/inspection/books.toscrape.com-catalogue-category-bo-d1.png`
- unavailable: identity.meta_description (absent) — no meta description
- unavailable: identity.canonical_url (absent) — no link[rel="canonical"]
- unavailable: structure.landmarks.main (absent) — no <main> element; sections were taken from the direct children of <body>
- console: 1 message(s), first: error: Mixed Content: The page at 'https://books.toscrape.com/catalogue/category/books/classics_6/index.html' was loaded
- failed requests: 1, first: script http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js: mixed-content

## Skipped
- by reason: depth×219, page_limit×32
- [page_limit] `https://books.toscrape.com/catalogue/category/books/philosophy_7/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/romance_8/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/womens-fiction_9/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/fiction_10/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/childrens_11/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/religion_12/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/nonfiction_13/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/music_14/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/default_15/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/science-fiction_16/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/sports-and-games_17/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/add-a-comment_18/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/fantasy_19/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/new-adult_20/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/young-adult_21/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/science_22/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/poetry_23/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/paranormal_24/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/art_25/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/psychology_26/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/autobiography_27/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/parenting_28/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/adult-fiction_29/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/humor_30/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/horror_31/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/history_32/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/food-and-drink_33/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/christian-fiction_34/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/business_35/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/biography_36/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/thriller_37/index.html` — max_pages 8 reached
- [page_limit] `https://books.toscrape.com/catalogue/category/books/contemporary_38/index.html` — max_pages 8 reached
- [depth] `https://books.toscrape.com/catalogue/category/books/philosophy_7/index.html` — depth 2 exceeds max_depth 1
- [depth] `https://books.toscrape.com/catalogue/category/books/romance_8/index.html` — depth 2 exceeds max_depth 1
- [depth] `https://books.toscrape.com/catalogue/category/books/womens-fiction_9/index.html` — depth 2 exceeds max_depth 1
- [depth] `https://books.toscrape.com/catalogue/category/books/fiction_10/index.html` — depth 2 exceeds max_depth 1
- [depth] `https://books.toscrape.com/catalogue/category/books/childrens_11/index.html` — depth 2 exceeds max_depth 1
- [depth] `https://books.toscrape.com/catalogue/category/books/religion_12/index.html` — depth 2 exceeds max_depth 1
- [depth] `https://books.toscrape.com/catalogue/category/books/nonfiction_13/index.html` — depth 2 exceeds max_depth 1
- [depth] `https://books.toscrape.com/catalogue/category/books/music_14/index.html` — depth 2 exceeds max_depth 1

## Evidence integrity
- every observed fact carries evidence; no inferred fact is missing a confidence
