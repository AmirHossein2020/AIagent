# Browser verification: Internet for people not profit Mozilla Global

- served at `http://127.0.0.1:51580`
- result: **PASSED** (23 passed)

| check | status | detail |
|---|---|---|
| route /en-US/ renders page-en-us | passed | h1 = 'Mozilla - Internet for people, not profit (US)', <title> = 'Mozilla - Internet for people, not profit (US) \| Internet for people, not profit — Mozilla Global' |
| route /en-US/ heading | passed | h1 text 'Mozilla - Internet for people, not profit (US)' |
| route /en-US/ document title | passed | <title> 'Mozilla - Internet for people, not profit (US) \| Internet for people, not profit — Mozilla Global' vs planned 'Mozilla - Internet for people, not profit (US)' |
| route /en-US/privacy/websites/cookie-settings/ renders page-en-us-privacy-websites-cookie-settings | passed | h1 = 'Cookie settings — Mozilla', <title> = 'Cookie settings — Mozilla \| Internet for people, not profit — Mozilla Global' |
| route /en-US/privacy/websites/cookie-settings/ heading | passed | h1 text 'Cookie settings — Mozilla' |
| route /en-US/privacy/websites/cookie-settings/ document title | passed | <title> 'Cookie settings — Mozilla \| Internet for people, not profit — Mozilla Global' vs planned 'Cookie settings — Mozilla' |
| route /en-US/products/ renders page-en-us-products | passed | h1 = 'Mozilla’s products — Mozilla (US) — Mozilla', <title> = 'Mozilla’s products — Mozilla (US) — Mozilla \| Internet for people, not profit — Mozilla Global' |
| route /en-US/products/ heading | passed | h1 text 'Mozilla’s products — Mozilla (US) — Mozilla' |
| route /en-US/products/ document title | passed | <title> 'Mozilla’s products — Mozilla (US) — Mozilla \| Internet for people, not profit — Mozilla Global' vs planned 'Mozilla’s products — Mozilla (US) — Mozilla' |
| route / renders page-root | passed | h1 = 'Internet for people, not profit — Mozilla Global', <title> = 'Internet for people, not profit — Mozilla Global' |
| route / heading | passed | h1 text 'Internet for people, not profit — Mozilla Global' |
| route / document title | passed | <title> 'Internet for people, not profit — Mozilla Global' vs planned 'Internet for people, not profit — Mozilla Global' |
| all declared routes rendered | passed | 4/4 declared pages rendered: ['page-en-us', 'page-en-us-privacy-websites-cookie-settings', 'page-en-us-products', 'page-root'] |
| route table matches the plan | passed | every route maps to its declared page id |
| shared layout renders | passed | header=1 primary nav=1 footer=1 |
| navigation link /en-US/products/ | passed | clicked /en-US/products/ -> page id page-en-us-products, hash '/en-US/products/' |
| internal navigation | passed | 1 internal destination(s) reached by clicking: ['/en-US/products/'] |
| unknown route | passed | #/this-route-was-never-inspected/ rendered the app's not-found page; hash kept: #/this-route-was-never-inspected/ |
| unresolved destinations are not links | passed | 15 unresolved destination(s) rendered as non-links, 0 relative href(s) invented |
| external destinations keep their observed URL | passed | 34 external link(s), e.g. https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products |
| no iframe embeds the source site | passed | 0 iframe(s) in the document |
| no runtime request reaches the source website | passed | requested hosts: ['none beyond the local server'] |
| no browser console errors | passed | 0 error(s) |

## Pages rendered

| route | page id | title in <title> | heading | screenshot |
|---|---|---|---|---|
| `/en-US/` | `page-en-us` | Mozilla - Internet for people, not profit (US) | Internet for people, not profit | Mozilla - Internet for people, not profit (US) | `f22_audit/mozilla.org/verification/screenshots/page-en-us.png` |
| `/en-US/privacy/websites/cookie-settings/` | `page-en-us-privacy-websites-cookie-settings` | Cookie settings — Mozilla | Internet for people, not profit — Mozilla Global | Cookie settings — Mozilla | `f22_audit/mozilla.org/verification/screenshots/page-en-us-privacy-websites-cookie-settings.png` |
| `/en-US/products/` | `page-en-us-products` | Mozilla’s products — Mozilla (US) — Mozilla | Internet for people, not profit —  | Mozilla’s products — Mozilla (US) — Mozilla | `f22_audit/mozilla.org/verification/screenshots/page-en-us-products.png` |
| `/` | `page-root` | Internet for people, not profit — Mozilla Global | Internet for people, not profit — Mozilla Global | `f22_audit/mozilla.org/verification/screenshots/page-root.png` |

