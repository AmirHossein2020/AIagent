# Browser verification: Welcome to Python org

- served at `http://127.0.0.1:51513`
- result: **PASSED** (24 passed)

| check | status | detail |
|---|---|---|
| route /community/ renders page-community | passed | h1 = 'Our Community \| Python.org', <title> = 'Our Community \| Python.org \| Welcome to Python.org' |
| route /community/ heading | passed | h1 text 'Our Community \| Python.org' |
| route /community/ document title | passed | <title> 'Our Community \| Python.org \| Welcome to Python.org' vs planned 'Our Community \| Python.org' |
| route /jobs/ renders page-jobs | passed | h1 = 'Python Job Board \| Python.org', <title> = 'Python Job Board \| Python.org \| Welcome to Python.org' |
| route /jobs/ heading | passed | h1 text 'Python Job Board \| Python.org' |
| route /jobs/ document title | passed | <title> 'Python Job Board \| Python.org \| Welcome to Python.org' vs planned 'Python Job Board \| Python.org' |
| route /psf-landing/ renders page-psf-landing | passed | h1 = 'Python Software Foundation', <title> = 'Python Software Foundation \| Welcome to Python.org' |
| route /psf-landing/ heading | passed | h1 text 'Python Software Foundation' |
| route /psf-landing/ document title | passed | <title> 'Python Software Foundation \| Welcome to Python.org' vs planned 'Python Software Foundation' |
| route / renders page-root | passed | h1 = 'Welcome to Python.org', <title> = 'Welcome to Python.org' |
| route / heading | passed | h1 text 'Welcome to Python.org' |
| route / document title | passed | <title> 'Welcome to Python.org' vs planned 'Welcome to Python.org' |
| all declared routes rendered | passed | 4/4 declared pages rendered: ['page-community', 'page-jobs', 'page-psf-landing', 'page-root'] |
| route table matches the plan | passed | every route maps to its declared page id |
| shared layout renders | passed | header=1 primary nav=1 footer=1 |
| navigation link /community/ | passed | clicked /community/ -> page id page-community, hash '/community/' |
| navigation link /jobs/ | passed | clicked /jobs/ -> page id page-jobs, hash '/jobs/' |
| internal navigation | passed | 2 internal destination(s) reached by clicking: ['/community/', '/jobs/'] |
| unknown route | passed | #/this-route-was-never-inspected/ rendered the app's not-found page; hash kept: #/this-route-was-never-inspected/ |
| unresolved destinations are not links | passed | 23 unresolved destination(s) rendered as non-links, 0 relative href(s) invented |
| external destinations keep their observed URL | passed | 8 external link(s), e.g. https://docs.python.org/ |
| no iframe embeds the source site | passed | 0 iframe(s) in the document |
| no runtime request reaches the source website | passed | requested hosts: ['none beyond the local server'] |
| no browser console errors | passed | 0 error(s) |

## Pages rendered

| route | page id | title in <title> | heading | screenshot |
|---|---|---|---|---|
| `/community/` | `page-community` | Our Community | Python.org | Welcome to Python.org | Our Community | Python.org | `f22_audit/python.org/verification/screenshots/page-community.png` |
| `/jobs/` | `page-jobs` | Python Job Board | Python.org | Welcome to Python.org | Python Job Board | Python.org | `f22_audit/python.org/verification/screenshots/page-jobs.png` |
| `/psf-landing/` | `page-psf-landing` | Python Software Foundation | Welcome to Python.org | Python Software Foundation | `f22_audit/python.org/verification/screenshots/page-psf-landing.png` |
| `/` | `page-root` | Welcome to Python.org | Welcome to Python.org | `f22_audit/python.org/verification/screenshots/page-root.png` |

