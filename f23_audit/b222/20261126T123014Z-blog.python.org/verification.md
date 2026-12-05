# Browser verification: Longform & Co.

- served at `http://127.0.0.1:61339`
- result: **PASSED** (50 passed, 3 skipped)

| check | status | detail |
|---|---|---|
| route / renders home | passed | h1 = 'Reporting on the systems people actually live inside.', <title> = 'Longform & Co. — Fewer stories, told properly.' |
| route /stories/ renders stories | passed | h1 = 'All stories', <title> = 'All stories' |
| route /topics/ renders topics | passed | h1 = 'Topics', <title> = 'Topics' |
| route /about/ renders about | passed | h1 = 'About', <title> = 'About' |
| route /stories/last-mile-delivery-app/ renders article-last-mile-delivery-app | passed | h1 = 'The last mile of the delivery app', <title> = 'The last mile of the delivery app' |
| route /stories/library-that-lent-tools/ renders article-library-that-lent-tools | passed | h1 = 'A library that lent tools, then trust', <title> = 'A library that lent tools, then trust' |
| route /stories/power-cut-and-uptime/ renders article-power-cut-and-uptime | passed | h1 = 'What a power cut teaches about uptime', <title> = 'What a power cut teaches about uptime' |
| route /stories/rewrite-the-terms/ renders article-rewrite-the-terms | passed | h1 = 'Nobody reads the terms, so rewrite them', <title> = 'Nobody reads the terms, so rewrite them' |
| route /topics/cities/ renders topic-cities | passed | h1 = 'Cities', <title> = 'Cities' |
| route /topics/communities/ renders topic-communities | passed | h1 = 'Communities', <title> = 'Communities' |
| route /topics/infrastructure/ renders topic-infrastructure | passed | h1 = 'Infrastructure', <title> = 'Infrastructure' |
| all declared routes rendered | passed | 11/11 routes rendered: ['about', 'article-last-mile-delivery-app', 'article-library-that-lent-tools', 'article-power-cut-and-uptime', 'article-rewrite-the-terms', 'home', 'stories', 'topic-cities', 'topic-communities', 'topic-infrastructure', 'topics'] |
| shared layout renders | passed | {'header': 1, 'nav': 1, 'footer': 1, 'main': 1} |
| navigation link /stories/ | passed | clicked /stories/, hash is '/stories/' |
| navigation link /topics/ | passed | clicked /topics/, hash is '/topics/' |
| navigation link /about/ | passed | clicked /about/, hash is '/about/' |
| header navigation works | passed | 3 destination(s) reached by clicking: ['/stories/', '/topics/', '/about/'] |
| unknown route | passed | the app answered an unknown route with its own not-found page |
| catalogue lists every title | skipped | this site has no catalogue |
| product cards open a detail page | skipped | this site has no product detail page |
| archive search filters its own stories | passed | query 'Couriers': expected 1, page shows 1 |
| archive search explains an empty result | passed | empty state present: True, results: 0 |
| archive filter narrows to one subject | passed | subject 'Cities': expected 1, page shows 1 with subjects ['Cities'] |
| reading list saves a story | passed | saved count 1, list text 'The last mile of the delivery app' |
| reading list can be emptied | passed | saved count after toggling off: 0 |
| newsletter rejects a bad address | passed | error shown: True |
| newsletter confirms a valid address | passed | confirmation shown: True |
| story renders as an article | passed | h1 = ['The last mile of the delivery app'], brief title = 'The last mile of the delivery app' |
| article carries sample-labelled metadata | passed | meta: True, sample label: True |
| article body renders its structured blocks | passed | 10 rendered block(s) for 10 in the brief |
| related story links navigate | passed | clicked '/stories/library-that-lent-tools/', hash is '/stories/library-that-lent-tools/' |
| listing opens a story | passed | story 'last-mile-delivery-app' expected at '/stories/last-mile-delivery-app/', hash is '/stories/last-mile-delivery-app/' |
| topic navigation reaches a category listing | passed | clicked '/topics/cities/', hash '/topics/cities/', 1 story(ies) listed |
| documentation sidebar navigates | skipped | this site is not documentation |
| no broken internal links | passed | 288 internal link(s) checked; broken: [] |
| brand is rendered | passed | brand 'Longform & Co.' in header: True, in <title>: True |
| logo mark is the generated monogram | passed | header mark reads 'L&Co', brief says 'L&Co' |
| design tokens are the ones the brief derived | passed | brand mark background 'rgb(77, 45, 118)', brief accent 'rgb(77, 45, 118)' |
| body type is not the reference's font | passed | body font '"Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif' vs reference first family 'Inter' |
| accent hue is shifted from the reference | passed | new accent rgb(77, 45, 118) is 26° from reference rgb(26, 26, 46) |
| no reference heading is reused as text | passed | ; 10 reference phrases checked |
| mobile layout has no horizontal overflow | passed | document width exceeds the 390px viewport by 0px |
| mobile menu control is visible | passed | menu toggle visible at 390px: True |
| mobile navigation is collapsed by default | passed | nav list visible before opening: False |
| mobile menu opens | passed | aria-expanded=true, a nav link is visible: True |
| mobile menu navigates and closes | passed | arrived at /stories/: True, menu closed: True |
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
| `/` | `home` | Longform & Co. — Fewer stories, told properly. | Reporting on the systems people actually live inside. | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/home-desktop.png` | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/home-mobile.png` |
| `/stories/` | `stories` | All stories | All stories | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/stories-desktop.png` | — |
| `/topics/` | `topics` | Topics | Topics | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/topics-desktop.png` | — |
| `/about/` | `about` | About | About | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/about-desktop.png` | — |
| `/stories/last-mile-delivery-app/` | `article-last-mile-delivery-app` | The last mile of the delivery app | The last mile of the delivery app | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/article-last-mile-delivery-app-desktop.png` | — |
| `/stories/library-that-lent-tools/` | `article-library-that-lent-tools` | A library that lent tools, then trust | A library that lent tools, then trust | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/article-library-that-lent-tools-desktop.png` | — |
| `/stories/power-cut-and-uptime/` | `article-power-cut-and-uptime` | What a power cut teaches about uptime | What a power cut teaches about uptime | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/article-power-cut-and-uptime-desktop.png` | — |
| `/stories/rewrite-the-terms/` | `article-rewrite-the-terms` | Nobody reads the terms, so rewrite them | Nobody reads the terms, so rewrite them | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/article-rewrite-the-terms-desktop.png` | — |
| `/topics/cities/` | `topic-cities` | Cities | Cities | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/topic-cities-desktop.png` | — |
| `/topics/communities/` | `topic-communities` | Communities | Communities | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/topic-communities-desktop.png` | — |
| `/topics/infrastructure/` | `topic-infrastructure` | Infrastructure | Infrastructure | `f23_audit/b222/20261126T123014Z-blog.python.org/screenshots/topic-infrastructure-desktop.png` | — |
