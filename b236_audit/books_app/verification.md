# Browser verification: Paper & Pine

- served at `http://127.0.0.1:34966`
- result: **PASSED** (56 passed, 3 skipped)

| check | status | detail |
|---|---|---|
| route / renders home | passed | h1 = 'Nine books on the shelf. Each one read by us.', <title> = 'Paper & Pine — Books worth the shelf space.' |
| route /catalogue/ renders catalogue | passed | h1 = 'The shelves', <title> = 'The shelves' |
| route /about/ renders about | passed | h1 = 'About the shop', <title> = 'About the shop' |
| route /contact/ renders contact | passed | h1 = 'Contact', <title> = 'Contact' |
| route /catalogue/the-cartographer-s-ledger/ renders product-the-cartographer-s-ledger | passed | h1 = "The Cartographer's Ledger", <title> = "The Cartographer's Ledger" |
| route /catalogue/salt-roads-of-the-north/ renders product-salt-roads-of-the-north | passed | h1 = 'Salt Roads of the North', <title> = 'Salt Roads of the North' |
| route /catalogue/a-quiet-kind-of-evidence/ renders product-a-quiet-kind-of-evidence | passed | h1 = 'A Quiet Kind of Evidence', <title> = 'A Quiet Kind of Evidence' |
| route /catalogue/bread-salt-patience/ renders product-bread-salt-patience | passed | h1 = 'Bread, Salt, Patience', <title> = 'Bread, Salt, Patience' |
| route /catalogue/small-rooms-good-light/ renders product-small-rooms-good-light | passed | h1 = 'Small Rooms, Good Light', <title> = 'Small Rooms, Good Light' |
| route /catalogue/the-lighthouse-keeper-s-almanac/ renders product-the-lighthouse-keeper-s-almanac | passed | h1 = "The Lighthouse Keeper's Almanac", <title> = "The Lighthouse Keeper's Almanac" |
| route /catalogue/everything-we-told-the-river/ renders product-everything-we-told-the-river | passed | h1 = 'Everything We Told the River', <title> = 'Everything We Told the River' |
| route /catalogue/field-notes-on-walking/ renders product-field-notes-on-walking | passed | h1 = 'Field Notes on Walking', <title> = 'Field Notes on Walking' |
| route /catalogue/the-understudy-s-alibi/ renders product-the-understudy-s-alibi | passed | h1 = "The Understudy's Alibi", <title> = "The Understudy's Alibi" |
| all declared routes rendered | passed | 13/13 routes rendered: ['about', 'catalogue', 'contact', 'home', 'product-a-quiet-kind-of-evidence', 'product-bread-salt-patience', 'product-everything-we-told-the-river', 'product-field-notes-on-walking', 'product-salt-roads-of-the-north', 'product-small-rooms-good-light', 'product-the-cartographer-s-ledger', 'product-the-lighthouse-keeper-s-almanac', 'product-the-understudy-s-alibi'] |
| shared layout renders | passed | {'header': 1, 'nav': 1, 'footer': 1, 'main': 1} |
| navigation link /catalogue/ | passed | clicked /catalogue/, hash is '/catalogue/' |
| navigation link /about/ | passed | clicked /about/, hash is '/about/' |
| navigation link /contact/ | passed | clicked /contact/, hash is '/contact/' |
| header navigation works | passed | 3 destination(s) reached by clicking: ['/catalogue/', '/about/', '/contact/'] |
| unknown route | passed | the app answered an unknown route with its own not-found page |
| catalogue shows every title | passed | 9 of 9 titles listed before filtering |
| catalogue search filters its own data | passed | query 'Vale': expected 1 title(s), page shows 1 (['book-1']) |
| catalogue search explains an empty result | passed | empty state present: True, results: 0 |
| catalogue empty state can be cleared | passed | 9 of 9 titles after clearing |
| catalogue filter narrows to one shelf | passed | shelf 'Cooking': expected 1, page shows 1 with shelves ['Cooking'] |
| catalogue sorting reorders by price | passed | cheapest is book-9 (11.99), first card is book-9 |
| bag counts added items | passed | count after one add: 1, after two: 2 |
| bag totals the items | passed | summary '2 items · £28.00', expected '£28.00' |
| bag quantity can be reduced | passed | count after stepping one item down: 1 |
| bag can be emptied | passed | count after emptying: 0 |
| product cards open a detail page | passed | detail rendered: True, route '/catalogue/the-cartographer-s-ledger/', url 'http://127.0.0.1:34966/#/catalogue/the-cartographer-s-ledger/' |
| product detail adds to the shared bag | passed | header bag count '2', confirmation shown: True |
| product detail links to related pieces | passed | 3 related product card(s) |
| archive lists its own stories | skipped | this site has no editorial listing |
| questions expand | passed | first question open: True, answer text present: True |
| contact form validates before sending | passed | 3 field error(s) for 3 required field(s); success shown: False |
| contact form rejects a malformed email | passed | email error shown: True |
| contact form confirms a valid message | passed | confirmation panel rendered after a valid submit |
| story renders as an article | skipped | this site is not editorial |
| documentation sidebar navigates | skipped | this site is not documentation |
| no broken internal links | passed | 233 internal link(s) checked; broken: [] |
| brand is rendered | passed | brand 'Paper & Pine' in header: True, in <title>: True |
| logo mark is the generated monogram | passed | header mark reads 'P&P', brief says 'P&P' |
| design tokens are the ones the brief derived | passed | brand mark background 'rgb(64, 96, 201)', brief accent 'rgb(64, 96, 201)' |
| body type is not the reference's font | passed | body font 'Inter, "Segoe UI", system-ui, -apple-system, Helvetica, Arial, sans-serif' vs reference first family 'Helvetica Neue' |
| accent hue is shifted from the reference | passed | new accent rgb(64, 96, 201) is 18° from reference rgb(66, 139, 202) |
| no reference heading is reused as text | passed | ; 8 reference phrases checked |
| mobile layout has no horizontal overflow | passed | document width exceeds the 390px viewport by 0px |
| mobile menu control is visible | passed | menu toggle visible at 390px: True |
| mobile navigation is collapsed by default | passed | nav list visible before opening: False |
| mobile menu opens | passed | aria-expanded=true, a nav link is visible: True |
| mobile menu navigates and closes | passed | arrived at /catalogue/: True, menu closed: True |
| desktop navigation is inline | passed | nav list visible and the menu toggle hidden at 1280px |
| tablet layout has no horizontal overflow | passed | document width exceeds the 768px viewport by 0px |
| tablet navigation uses the compact menu | passed | menu toggle visible at 768px: True |
| nothing embeds the reference | passed | 0 iframe(s) |
| no runtime request reaches the reference site | passed | requested hosts: ['none beyond the local server'] |
| inspiration is attributed as text | passed | footer attribution element present: True |
| no browser console errors | passed | 0 error(s) |

## Pages rendered

| route | page id | document title | heading | desktop shot | mobile shot |
|---|---|---|---|---|---|
| `/` | `home` | Paper & Pine — Books worth the shelf space. | Nine books on the shelf. Each one read by us. | `b236_audit/screenshots/books/home-desktop.png` | `b236_audit/screenshots/books/home-mobile.png` |
| `/catalogue/` | `catalogue` | The shelves | The shelves | `b236_audit/screenshots/books/catalogue-desktop.png` | — |
| `/about/` | `about` | About the shop | About the shop | `b236_audit/screenshots/books/about-desktop.png` | — |
| `/contact/` | `contact` | Contact | Contact | `b236_audit/screenshots/books/contact-desktop.png` | — |
| `/catalogue/the-cartographer-s-ledger/` | `product-the-cartographer-s-ledger` | The Cartographer's Ledger | The Cartographer's Ledger | `b236_audit/screenshots/books/product-the-cartographer-s-ledger-desktop.png` | — |
| `/catalogue/salt-roads-of-the-north/` | `product-salt-roads-of-the-north` | Salt Roads of the North | Salt Roads of the North | `b236_audit/screenshots/books/product-salt-roads-of-the-north-desktop.png` | — |
| `/catalogue/a-quiet-kind-of-evidence/` | `product-a-quiet-kind-of-evidence` | A Quiet Kind of Evidence | A Quiet Kind of Evidence | `b236_audit/screenshots/books/product-a-quiet-kind-of-evidence-desktop.png` | — |
| `/catalogue/bread-salt-patience/` | `product-bread-salt-patience` | Bread, Salt, Patience | Bread, Salt, Patience | `b236_audit/screenshots/books/product-bread-salt-patience-desktop.png` | — |
| `/catalogue/small-rooms-good-light/` | `product-small-rooms-good-light` | Small Rooms, Good Light | Small Rooms, Good Light | `b236_audit/screenshots/books/product-small-rooms-good-light-desktop.png` | — |
| `/catalogue/the-lighthouse-keeper-s-almanac/` | `product-the-lighthouse-keeper-s-almanac` | The Lighthouse Keeper's Almanac | The Lighthouse Keeper's Almanac | `b236_audit/screenshots/books/product-the-lighthouse-keeper-s-almanac-desktop.png` | — |
| `/catalogue/everything-we-told-the-river/` | `product-everything-we-told-the-river` | Everything We Told the River | Everything We Told the River | `b236_audit/screenshots/books/product-everything-we-told-the-river-desktop.png` | — |
| `/catalogue/field-notes-on-walking/` | `product-field-notes-on-walking` | Field Notes on Walking | Field Notes on Walking | `b236_audit/screenshots/books/product-field-notes-on-walking-desktop.png` | — |
| `/catalogue/the-understudy-s-alibi/` | `product-the-understudy-s-alibi` | The Understudy's Alibi | The Understudy's Alibi | `b236_audit/screenshots/books/product-the-understudy-s-alibi-desktop.png` | — |
