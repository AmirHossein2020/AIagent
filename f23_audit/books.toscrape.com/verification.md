# Browser verification: Foxglove Books

- served at `http://127.0.0.1:18351`
- result: **PASSED** (41 passed, 1 skipped)

| check | status | detail |
|---|---|---|
| route / renders home | passed | h1 = 'Nine books on the shelf. Each one read by us.', <title> = 'Foxglove Books — Find the next book you will press on a friend.' |
| route /catalogue/ renders catalogue | passed | h1 = 'The shelves', <title> = 'The shelves' |
| route /about/ renders about | passed | h1 = 'About the shop', <title> = 'About the shop' |
| route /contact/ renders contact | passed | h1 = 'Contact', <title> = 'Contact' |
| all declared routes rendered | passed | 4/4 routes rendered: ['about', 'catalogue', 'contact', 'home'] |
| shared layout renders | passed | {'header': 1, 'nav': 1, 'footer': 1, 'main': 1} |
| navigation link /catalogue/ | passed | clicked /catalogue/, hash is '/catalogue/' |
| navigation link /about/ | passed | clicked /about/, hash is '/about/' |
| navigation link /contact/ | passed | clicked /contact/, hash is '/contact/' |
| header navigation works | passed | 3 destination(s) reached by clicking: ['/catalogue/', '/about/', '/contact/'] |
| unknown route | passed | the app answered an unknown route with its own not-found page |
| catalogue shows every title | passed | 9 of 9 titles listed before filtering |
| catalogue search filters its own data | passed | query 'Haddad': expected 1 title(s), page shows 1 (['book-1']) |
| catalogue search explains an empty result | passed | empty state present: True, results: 0 |
| catalogue empty state can be cleared | passed | 9 of 9 titles after clearing |
| catalogue filter narrows to one shelf | passed | shelf 'Cooking': expected 1, page shows 1 with shelves ['Cooking'] |
| catalogue sorting reorders by price | passed | cheapest is book-6 (11.99), first card is book-6 |
| bag counts added items | passed | count after one add: 1, after two: 2 |
| bag totals the items | passed | summary '2 items · £52.00', expected '£52.00' |
| bag quantity can be reduced | passed | count after stepping one item down: 1 |
| bag can be emptied | passed | count after emptying: 0 |
| archive lists its own stories | skipped | this site has no editorial listing |
| questions expand | passed | first question open: True, answer text present: True |
| contact form validates before sending | passed | 3 field error(s) for 3 required field(s); success shown: False |
| contact form rejects a malformed email | passed | email error shown: True |
| contact form confirms a valid message | passed | confirmation panel rendered after a valid submit |
| brand is rendered | passed | brand 'Foxglove Books' in header: True, in <title>: True |
| logo mark is the generated monogram | passed | header mark reads 'FB', brief says 'FB' |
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
| nothing embeds the reference | passed | 0 iframe(s) |
| no runtime request reaches the reference site | passed | requested hosts: ['none beyond the local server'] |
| inspiration is attributed as text | passed | footer attribution element present: True |
| no browser console errors | passed | 0 error(s) |

## Pages rendered

| route | page id | document title | heading | desktop shot | mobile shot |
|---|---|---|---|---|---|
| `/` | `home` | Foxglove Books — Find the next book you will press on a friend. | Nine books on the shelf. Each one read by us. | `f23_audit/books.toscrape.com/verification/screenshots/home-desktop.png` | `f23_audit/books.toscrape.com/verification/screenshots/home-mobile.png` |
| `/catalogue/` | `catalogue` | The shelves | The shelves | `f23_audit/books.toscrape.com/verification/screenshots/catalogue-desktop.png` | — |
| `/about/` | `about` | About the shop | About the shop | `f23_audit/books.toscrape.com/verification/screenshots/about-desktop.png` | — |
| `/contact/` | `contact` | Contact | Contact | `f23_audit/books.toscrape.com/verification/screenshots/contact-desktop.png` | — |
