# Browser verification: Clearframe

- served at `http://127.0.0.1:24909`
- result: **PASSED** (36 passed, 3 skipped)

| check | status | detail |
|---|---|---|
| route / renders home | passed | h1 = 'Answers that still match the version you are running.', <title> = 'Clearframe: Documentation that keeps up with your stack.' |
| route /docs/ renders docs | passed | h1 = 'Getting started', <title> = 'Getting started' |
| route /docs/guides/search/ renders guide-search | passed | h1 = 'Search and indexing', <title> = 'Search and indexing' |
| route /docs/reference/client/ renders reference-client | passed | h1 = 'Client reference', <title> = 'Client reference' |
| route /changelog/ renders changelog | passed | h1 = 'Changelog', <title> = 'Changelog' |
| all declared routes rendered | passed | 5/5 routes rendered: ['changelog', 'docs', 'guide-search', 'home', 'reference-client'] |
| shared layout renders | passed | {'header': 1, 'nav': 1, 'footer': 1, 'main': 1} |
| navigation link /docs/ | passed | clicked /docs/, hash is '/docs/' |
| navigation link /docs/guides/search/ | passed | clicked /docs/guides/search/, hash is '/docs/guides/search/' |
| navigation link /docs/reference/client/ | passed | clicked /docs/reference/client/, hash is '/docs/reference/client/' |
| header navigation works | passed | 3 destination(s) reached by clicking: ['/docs/', '/docs/guides/search/', '/docs/reference/client/'] |
| unknown route | passed | the app answered an unknown route with its own not-found page |
| catalogue lists every title | skipped | this site has no catalogue |
| archive lists its own stories | skipped | this site has no editorial listing |
| reference search filters its own entries | passed | query 'record': expected 1, page shows 1 |
| story renders as an article | skipped | this site is not editorial |
| documentation sidebar lists the tree | passed | 4 sidebar links: ['docs', 'changelog', 'guide-search', 'reference-client'] |
| sidebar marks the active page | passed | active sidebar item(s): ['docs'], current page 'docs' |
| sidebar link navigates and moves the active state | passed | clicked 'changelog' -> '/changelog/', active ['changelog'] |
| code block copies its contents | passed | button label 'Copy' -> 'Copied' |
| code block carries readable code | passed | 66 characters of code rendered |
| previous/next pager navigates | passed | next href '#/docs/guides/search/', hash '/docs/guides/search/' |
| no broken internal links | passed | 85 internal link(s) checked; broken: [] |
| brand is rendered | passed | brand 'Clearframe' in header: True, in <title>: True |
| logo mark is the generated monogram | passed | header mark reads 'CF', brief says 'CF' |
| design tokens are the ones the brief derived | passed | brand mark background 'rgb(14, 104, 178)', brief accent 'rgb(14, 104, 178)' |
| body type is not the reference's font | passed | body font 'Inter, "Segoe UI", Roboto, Helvetica, Arial, sans-serif' vs reference first family '-apple-system' |
| accent hue is shifted from the reference | passed | new accent rgb(14, 104, 178) is 12° from reference rgb(0, 144, 192) |
| no reference heading is reused as text | passed | ; 10 reference phrases checked |
| mobile layout has no horizontal overflow | passed | document width exceeds the 390px viewport by 0px |
| mobile menu control is visible | passed | menu toggle visible at 390px: True |
| mobile navigation is collapsed by default | passed | nav list visible before opening: False |
| mobile menu opens | passed | aria-expanded=true, a nav link is visible: True |
| mobile menu navigates and closes | passed | arrived at /docs/: True, menu closed: True |
| desktop navigation is inline | passed | nav list visible and the menu toggle hidden at 1280px |
| nothing embeds the reference | passed | 0 iframe(s) |
| no runtime request reaches the reference site | passed | requested hosts: ['none beyond the local server'] |
| inspiration is attributed as text | passed | footer attribution element present: True |
| no browser console errors | passed | 0 error(s) |

## Pages rendered

| route | page id | document title | heading | desktop shot | mobile shot |
|---|---|---|---|---|---|
| `/` | `home` | Clearframe: Documentation that keeps up with your stack. | Answers that still match the version you are running. | `D:/p7/docs.python.org/screenshots/home-desktop.png` | `D:/p7/docs.python.org/screenshots/home-mobile.png` |
| `/docs/` | `docs` | Getting started | Getting started | `D:/p7/docs.python.org/screenshots/docs-desktop.png` | — |
| `/docs/guides/search/` | `guide-search` | Search and indexing | Search and indexing | `D:/p7/docs.python.org/screenshots/guide-search-desktop.png` | — |
| `/docs/reference/client/` | `reference-client` | Client reference | Client reference | `D:/p7/docs.python.org/screenshots/reference-client-desktop.png` | — |
| `/changelog/` | `changelog` | Changelog | Changelog | `D:/p7/docs.python.org/screenshots/changelog-desktop.png` | — |
