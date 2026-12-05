# Browser verification: Wellspring Foundation

- served at `http://127.0.0.1:34896`
- result: **PASSED** (36 passed, 5 skipped)

| check | status | detail |
|---|---|---|
| route / renders home | passed | h1 = 'Money, time and introductions for the people already doing the work.', <title> = 'Wellspring Foundation — Small grants, long relationships.' |
| route /programmes/ renders programmes | passed | h1 = 'Programmes', <title> = 'Programmes' |
| route /about/ renders about | passed | h1 = 'About', <title> = 'About' |
| route /contact/ renders contact | passed | h1 = 'Contact', <title> = 'Contact' |
| all declared routes rendered | passed | 4/4 routes rendered: ['about', 'contact', 'home', 'programmes'] |
| shared layout renders | passed | {'header': 1, 'nav': 1, 'footer': 1, 'main': 1} |
| navigation link /programmes/ | passed | clicked /programmes/, hash is '/programmes/' |
| navigation link /about/ | passed | clicked /about/, hash is '/about/' |
| navigation link /contact/ | passed | clicked /contact/, hash is '/contact/' |
| header navigation works | passed | 3 destination(s) reached by clicking: ['/programmes/', '/about/', '/contact/'] |
| unknown route | passed | the app answered an unknown route with its own not-found page |
| catalogue lists every title | skipped | this site has no catalogue |
| product cards open a detail page | skipped | this site has no product detail page |
| archive lists its own stories | skipped | this site has no editorial listing |
| questions expand | passed | first question open: True, answer text present: True |
| contact form validates before sending | passed | 3 field error(s) for 3 required field(s); success shown: False |
| contact form rejects a malformed email | passed | email error shown: True |
| contact form confirms a valid message | passed | confirmation panel rendered after a valid submit |
| newsletter rejects a bad address | passed | error shown: True |
| newsletter confirms a valid address | passed | confirmation shown: True |
| story renders as an article | skipped | this site is not editorial |
| documentation sidebar navigates | skipped | this site is not documentation |
| no broken internal links | passed | 40 internal link(s) checked; broken: [] |
| brand is rendered | passed | brand 'Wellspring Foundation' in header: True, in <title>: True |
| logo mark is the generated monogram | passed | header mark reads 'WF', brief says 'WF' |
| design tokens are the ones the brief derived | passed | brand mark background 'rgb(171, 96, 65)', brief accent 'rgb(171, 96, 65)' |
| body type is not the reference's font | passed | body font 'Inter, "Segoe UI", system-ui, -apple-system, Helvetica, Arial, sans-serif' vs reference first family 'SourceSansProRegular' |
| accent hue is shifted from the reference | passed | new accent rgb(171, 96, 65) is 18° from reference rgb(153, 153, 153) |
| no reference heading is reused as text | passed | ; 10 reference phrases checked |
| mobile layout has no horizontal overflow | passed | document width exceeds the 390px viewport by 0px |
| mobile menu control is visible | passed | menu toggle visible at 390px: True |
| mobile navigation is collapsed by default | passed | nav list visible before opening: False |
| mobile menu opens | passed | aria-expanded=true, a nav link is visible: True |
| mobile menu navigates and closes | passed | arrived at /programmes/: True, menu closed: True |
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
| `/` | `home` | Wellspring Foundation — Small grants, long relationships. | Money, time and introductions for the people already doing the work. | `b236_audit/screenshots/python/home-desktop.png` | `b236_audit/screenshots/python/home-mobile.png` |
| `/programmes/` | `programmes` | Programmes | Programmes | `b236_audit/screenshots/python/programmes-desktop.png` | — |
| `/about/` | `about` | About | About | `b236_audit/screenshots/python/about-desktop.png` | — |
| `/contact/` | `contact` | Contact | Contact | `b236_audit/screenshots/python/contact-desktop.png` | — |
