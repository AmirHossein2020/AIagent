# Generation brief: Chapterline (5616002ccd5a69e4)

- reference: `https://simonwillison.net/`
- reference category: **documentation website** (inferred, confidence 0.71)
- new brand: **Chapterline** — Every answer, one search away.
- pages: 5

## Category signals

| signal | weight | matched | basis |
|---|---|---|---|
| documentation routes | 3 | `Guides` | observed |
| documentation headings | 2 | `Guides` | observed |
| a nested route family shares one section prefix | 2 | `4 routes under /tags/: ['/tags/claude/', '/tags/claude-mytho` | observed |

## Reference design language (measured)

- accent: `#ffffff` (observed)
- surface: `#fdfdfd`
- type character: serif · body Nonepx · largest Nonepx
- radii: [3.0, 4.0, 5.0, 6.0, 8.0] · breakpoints: ['(max-width: 480px)', '(max-width: 800px)', '(max-width: 940px) and (min-width: 801px)', '(prefers-color-scheme: dark)']

## New design system (derived, contrast checked)

| role | value |
|---|---|
| ink | `#312925` |
| muted | `#76706e` |
| surface | `#fcfaf8` |
| raised | `#fefdfc` |
| sunken | `#f8f1ec` |
| accent | `#a0673c` |
| accent_text | `#956038` |
| accent_soft | `rgba(160, 103, 60, 0.12)` |
| on_accent | `#ffffff` |
| border | `rgba(106, 100, 96, 0.28)` |
| success | `#157347` |
| danger | `#a02828` |
| warning | `#8c5c0a` |

Contrast: {'ink_on_surface': 13.68, 'muted_on_surface': 4.68, 'on_accent_on_accent': 4.67, 'accent_text_on_surface': 5.03, 'accent_fill_is_decorative': True}

## Workflows

| workflow | evidence | new site |
|---|---|---|
| browse_listing | 7 page(s) render a long list: ['/about/', '/newsletters/', '/', '/tags/claude/'] | a filterable index of the product's own guides |
| refine_by_category | 4 sibling routes share the prefix '/tags/': /tags/claude/, /tags/claude-mythos-fable/, /ta | filter chips that narrow guides to one topic |
| search | 10 search control(s), e.g. 'Search this site' | a live search field over the product's own guides and reference |

## Pages

| route | role | title | sections |
|---|---|---|---|
| `/` | Overview | Chapterline: Every answer, one search away. | hero, features, stats, cta |
| `/docs/` | Docs | Getting started | article, code, pager |
| `/docs/guides/search/` | Search | Search and indexing | article, pager |
| `/docs/reference/client/` | Client reference | Client reference | modules, code, pager |
| `/changelog/` | Changelog | Changelog | releases, pager |

## New design decisions

- **colour** — New brand accent at hue 26° (#bc7d4e), shifted 26° from the reference's emphasis colour. _Inspired by: reference accent colour._
- **colour** — Neutral surfaces and ink are re-derived from the new accent, not copied from the reference. _Inspired by: reference surface colour._
- **typography** — Modular type scale from a 16px body size at a 1.25 ratio, with a variable display size. _Inspired by: reference type scale._
- **shape** — 5px corner radius, derived from the reference's corner samples. _Inspired by: 5 measured radius value(s)._
- **information architecture** — 5 pages with flat top-level navigation and a single shared header/footer. _Inspired by: reference primary menu with 0 item(s) and 0 unresolved destination(s)._
- **content** — Original documentation website copy written for a new brand in this category. _Inspired by: reference page roles and section order (not its text)._
- **interaction** — Search, filters, sorting, a local bag, a reading list, expandable questions and validated forms are implemented in the client against the new site's own data. _Inspired by: observed controls and listings._

## Assumptions

- The reference's category, page roles and design tokens are inferred from measured structure, not from a claim the reference makes about itself.
- Where the reference's backend behaviour was unobservable, the new site implements the client-side half only and says so in the interface.
- All documentation website catalogue data, prices, quotes and names are sample content written for this site; they describe no real product, person or transaction.

## Unknowns

- The reference's server behaviour, data model and analytics are outside what an inspection can observe.
- Language switching, personalisation and A/B variants of the reference are not reproduced.
- The new site is a demonstration: it has no database, no accounts and no payment integration.

### Recorded as unobserved in the plan

- form submission: no form was submitted during inspection, so validation, error surfaces and any server-side effect are unknown
- control activation: clicks, toggles, menus and tabs were counted, never exercised
- client-side state: tabs, modals, accordions and client routing were not measured
- authentication: access-controlled areas were not inspected
- data mutation: no create, update or delete was performed, so write behaviour is unknown
