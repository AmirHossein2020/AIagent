# Generation brief: Clearframe (f5e801c488f32e31)

- reference: `https://docs.python.org/3/tutorial/`
- reference category: **documentation website** (inferred, confidence 0.8)
- new brand: **Clearframe** — Documentation that keeps up with your stack.
- pages: 5

## Category signals

| signal | weight | matched | basis |
|---|---|---|---|
| documentation routes | 3 | `tutorial` | observed |
| the page exposes documentation navigation affordances | 3 | `2 section-navigation blocks` | observed |
| documentation headings | 2 | `tutorial` | observed |
| a nested route family shares one section prefix | 2 | `7 routes under /3/: ['/3/bugs.html', '/3/genindex.html', '/3` | observed |

## Reference design language (measured)

- accent: `#0090c0` (observed)
- surface: `#ffffff`
- type character: serif · body Nonepx · largest Nonepx
- radii: [3.0, 5.0] · breakpoints: ['(max-width: 1023px)', '(max-width: 600px)', '(min-width: 1024px)', 'only screen', 'print']

## New design system (derived, contrast checked)

| role | value |
|---|---|
| ink | `#112537` |
| muted | `#616e7a` |
| surface | `#f5f9fc` |
| raised | `#fafcfe` |
| sunken | `#e5eff7` |
| accent | `#0e68b2` |
| accent_text | `#0e68b2` |
| accent_soft | `rgba(14, 104, 178, 0.12)` |
| on_accent | `#ffffff` |
| border | `rgba(81, 96, 110, 0.28)` |
| success | `#157347` |
| danger | `#a02828` |
| warning | `#8c5c0a` |

Contrast: {'ink_on_surface': 14.76, 'muted_on_surface': 4.94, 'on_accent_on_accent': 5.77, 'accent_text_on_surface': 5.45, 'accent_fill_is_decorative': True}

## Workflows

| workflow | evidence | new site |
|---|---|---|
| browse_listing | 7 page(s) render a long list: ['/3/bugs.html', '/3/genindex.html', '/3/improve-page.html', | a filterable index of the product's own guides |
| refine_by_category | 7 sibling routes share the prefix '/3/': /3/bugs.html, /3/genindex.html, /3/improve-page.h | filter chips that narrow guides to one topic |
| search | 21 search control(s), e.g. 'Quick search' | a live search field over the product's own guides and reference |

## Pages

| route | role | title | sections |
|---|---|---|---|
| `/` | Overview | Clearframe: Documentation that keeps up with your stack. | hero, features, stats, cta |
| `/docs/` | Docs | Getting started | article, code, pager |
| `/docs/guides/search/` | Search | Search and indexing | article, pager |
| `/docs/reference/client/` | Client reference | Client reference | modules, code, pager |
| `/changelog/` | Changelog | Changelog | releases, pager |

## New design decisions

- **colour** — New brand accent at hue 207° (#0e68b2), shifted 12° from the reference's emphasis colour. _Inspired by: reference accent colour._
- **colour** — Neutral surfaces and ink are re-derived from the new accent, not copied from the reference. _Inspired by: reference surface colour._
- **typography** — Modular type scale from a 16px body size at a 1.25 ratio, with a variable display size. _Inspired by: reference type scale._
- **shape** — 4px corner radius, derived from the reference's corner samples. _Inspired by: 2 measured radius value(s)._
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
