# Browser verification: Mallow & Thread

- served at `http://127.0.0.1:61202`
- result: **PASSED** (59 passed, 3 skipped)

| check | status | detail |
|---|---|---|
| route / renders home | passed | h1 = 'A doll, a wardrobe, and a box to keep it all in.', <title> = 'Mallow & Thread — Small dolls, made to be kept.' |
| route /catalogue/ renders catalogue | passed | h1 = 'The whole collection', <title> = 'The whole collection' |
| route /collections/dolls/ renders collection-dolls | passed | h1 = 'Dolls', <title> = 'Dolls' |
| route /collections/wardrobe/ renders collection-wardrobe | passed | h1 = 'Wardrobe', <title> = 'Wardrobe' |
| route /collections/keepsake-boxes/ renders collection-keepsake-boxes | passed | h1 = 'Keepsake boxes', <title> = 'Keepsake boxes' |
| route /catalogue/the-keepsake-box/ renders product-the-keepsake-box | passed | h1 = 'The Keepsake Box', <title> = 'The Keepsake Box' |
| route /catalogue/little-treasures-case/ renders product-little-treasures-case | passed | h1 = 'Little Treasures Case', <title> = 'Little Treasures Case' |
| route /catalogue/bow-button-set/ renders product-bow-button-set | passed | h1 = 'Bow & Button Set', <title> = 'Bow & Button Set' |
| route /catalogue/mila-in-the-meadow/ renders product-mila-in-the-meadow | passed | h1 = 'Mila in the Meadow', <title> = 'Mila in the Meadow' |
| route /catalogue/nori-the-night-owl/ renders product-nori-the-night-owl | passed | h1 = 'Nori the Night Owl', <title> = 'Nori the Night Owl' |
| route /catalogue/poppy-patchwork/ renders product-poppy-patchwork | passed | h1 = 'Poppy Patchwork', <title> = 'Poppy Patchwork' |
| route /catalogue/sunday-pinafore/ renders product-sunday-pinafore | passed | h1 = 'Sunday Pinafore', <title> = 'Sunday Pinafore' |
| route /catalogue/ribbon-trim-cardigan/ renders product-ribbon-trim-cardigan | passed | h1 = 'Ribbon-Trim Cardigan', <title> = 'Ribbon-Trim Cardigan' |
| route /catalogue/star-print-pyjamas/ renders product-star-print-pyjamas | passed | h1 = 'Star-Print Pyjamas', <title> = 'Star-Print Pyjamas' |
| route /about/ renders about | passed | h1 = 'A small workshop for small worlds', <title> = 'A small workshop for small worlds' |
| route /contact/ renders contact | passed | h1 = 'Write to the atelier', <title> = 'Write to the atelier' |
| all declared routes rendered | passed | 16/16 routes rendered: ['about', 'catalogue', 'collection-dolls', 'collection-keepsake-boxes', 'collection-wardrobe', 'contact', 'home', 'product-bow-button-set', 'product-little-treasures-case', 'product-mila-in-the-meadow', 'product-nori-the-night-owl', 'product-poppy-patchwork', 'product-ribbon-trim-cardigan', 'product-star-print-pyjamas', 'product-sunday-pinafore', 'product-the-keepsake-box'] |
| shared layout renders | passed | {'header': 1, 'nav': 1, 'footer': 1, 'main': 1} |
| navigation link /catalogue/ | passed | clicked /catalogue/, hash is '/catalogue/' |
| navigation link /about/ | passed | clicked /about/, hash is '/about/' |
| navigation link /contact/ | passed | clicked /contact/, hash is '/contact/' |
| header navigation works | passed | 3 destination(s) reached by clicking: ['/catalogue/', '/about/', '/contact/'] |
| unknown route | passed | the app answered an unknown route with its own not-found page |
| catalogue shows every title | passed | 9 of 9 titles listed before filtering |
| catalogue search filters its own data | passed | query 'Thread': expected 2 title(s), page shows 2 (['doll-the-keepsake-box', 'doll-little-treasures-case']) |
| catalogue search explains an empty result | passed | empty state present: True, results: 0 |
| catalogue empty state can be cleared | passed | 9 of 9 titles after clearing |
| catalogue filter narrows to one shelf | passed | shelf 'Dolls': expected 3, page shows 3 with shelves ['Dolls'] |
| catalogue sorting reorders by price | passed | cheapest is doll-bow-button-set (16.0), first card is doll-bow-button-set |
| bag counts added items | passed | count after one add: 1, after two: 2 |
| bag totals the items | passed | summary '2 items · £68.00', expected '£68.00' |
| bag quantity can be reduced | passed | count after stepping one item down: 1 |
| bag can be emptied | passed | count after emptying: 0 |
| product cards open a detail page | passed | detail rendered: True, route '/catalogue/the-keepsake-box/', url 'http://127.0.0.1:61202/#/catalogue/the-keepsake-box/' |
| product detail adds to the shared bag | passed | header bag count '2', confirmation shown: True |
| product detail links to related pieces | passed | 3 related product card(s) |
| archive lists its own stories | skipped | this site has no editorial listing |
| questions expand | passed | first question open: True, answer text present: True |
| contact form validates before sending | passed | 3 field error(s) for 3 required field(s); success shown: False |
| contact form rejects a malformed email | passed | email error shown: True |
| contact form confirms a valid message | passed | confirmation panel rendered after a valid submit |
| story renders as an article | skipped | this site is not editorial |
| documentation sidebar navigates | skipped | this site is not documentation |
| no broken internal links | passed | 285 internal link(s) checked; broken: [] |
| brand is rendered | passed | brand 'Mallow & Thread' in header: True, in <title>: True |
| logo mark is the generated monogram | passed | header mark reads 'M&T', brief says 'M&T' |
| design tokens are the ones the brief derived | passed | brand mark background 'rgb(110, 45, 118)', brief accent 'rgb(110, 45, 118)' |
| body type is not the reference's font | passed | body font 'Inter, "Segoe UI", system-ui, -apple-system, Helvetica, Arial, sans-serif' vs reference first family 'iranSansX' |
| accent hue is shifted from the reference | passed | new accent rgb(110, 45, 118) is 18° from reference rgb(35, 21, 45) |
| no reference heading is reused as text | passed | ; 10 reference phrases checked |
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
| `/` | `home` | Mallow & Thread — Small dolls, made to be kept. | A doll, a wardrobe, and a box to keep it all in. | `f23_audit/dukadoll.com/screenshots/home-desktop.png` | `f23_audit/dukadoll.com/screenshots/home-mobile.png` |
| `/catalogue/` | `catalogue` | The whole collection | The whole collection | `f23_audit/dukadoll.com/screenshots/catalogue-desktop.png` | — |
| `/collections/dolls/` | `collection-dolls` | Dolls | Dolls | `f23_audit/dukadoll.com/screenshots/collection-dolls-desktop.png` | — |
| `/collections/wardrobe/` | `collection-wardrobe` | Wardrobe | Wardrobe | `f23_audit/dukadoll.com/screenshots/collection-wardrobe-desktop.png` | — |
| `/collections/keepsake-boxes/` | `collection-keepsake-boxes` | Keepsake boxes | Keepsake boxes | `f23_audit/dukadoll.com/screenshots/collection-keepsake-boxes-desktop.png` | — |
| `/catalogue/the-keepsake-box/` | `product-the-keepsake-box` | The Keepsake Box | The Keepsake Box | `f23_audit/dukadoll.com/screenshots/product-the-keepsake-box-desktop.png` | — |
| `/catalogue/little-treasures-case/` | `product-little-treasures-case` | Little Treasures Case | Little Treasures Case | `f23_audit/dukadoll.com/screenshots/product-little-treasures-case-desktop.png` | — |
| `/catalogue/bow-button-set/` | `product-bow-button-set` | Bow & Button Set | Bow & Button Set | `f23_audit/dukadoll.com/screenshots/product-bow-button-set-desktop.png` | — |
| `/catalogue/mila-in-the-meadow/` | `product-mila-in-the-meadow` | Mila in the Meadow | Mila in the Meadow | `f23_audit/dukadoll.com/screenshots/product-mila-in-the-meadow-desktop.png` | — |
| `/catalogue/nori-the-night-owl/` | `product-nori-the-night-owl` | Nori the Night Owl | Nori the Night Owl | `f23_audit/dukadoll.com/screenshots/product-nori-the-night-owl-desktop.png` | — |
| `/catalogue/poppy-patchwork/` | `product-poppy-patchwork` | Poppy Patchwork | Poppy Patchwork | `f23_audit/dukadoll.com/screenshots/product-poppy-patchwork-desktop.png` | — |
| `/catalogue/sunday-pinafore/` | `product-sunday-pinafore` | Sunday Pinafore | Sunday Pinafore | `f23_audit/dukadoll.com/screenshots/product-sunday-pinafore-desktop.png` | — |
| `/catalogue/ribbon-trim-cardigan/` | `product-ribbon-trim-cardigan` | Ribbon-Trim Cardigan | Ribbon-Trim Cardigan | `f23_audit/dukadoll.com/screenshots/product-ribbon-trim-cardigan-desktop.png` | — |
| `/catalogue/star-print-pyjamas/` | `product-star-print-pyjamas` | Star-Print Pyjamas | Star-Print Pyjamas | `f23_audit/dukadoll.com/screenshots/product-star-print-pyjamas-desktop.png` | — |
| `/about/` | `about` | A small workshop for small worlds | A small workshop for small worlds | `f23_audit/dukadoll.com/screenshots/about-desktop.png` | — |
| `/contact/` | `contact` | Write to the atelier | Write to the atelier | `f23_audit/dukadoll.com/screenshots/contact-desktop.png` | — |
