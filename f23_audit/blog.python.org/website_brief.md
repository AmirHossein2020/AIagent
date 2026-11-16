# Generation brief: Longform & Co. (a597e485cac58e19)

- reference: `https://blog.python.org/`
- reference category: **editorial website** (inferred, confidence 0.67)
- new brand: **Longform & Co.** — Fewer stories, told properly.
- pages: 11

## Category signals

| signal | weight | matched | basis |
|---|---|---|---|
| articles are published at dated routes | 4 | `5 route(s) follow /YYYY/MM/: ['/2026/10/python-3151-3149-313` | observed |
| editorial routes | 3 | `blog` | observed |
| multiple articles share one dated template | 2 | `5 dated article routes: ['/2026/10/python-3151-3149-31317/',` | observed |

## Reference design language (measured)

- accent: `#1a1a2e` (observed)
- surface: `#fafaf9`
- type character: serif · body Nonepx · largest Nonepx
- radii: [6.0, 8.0, 12.0] · breakpoints: []

## New design system (derived, contrast checked)

| role | value |
|---|---|
| ink | `#1d1a2c` |
| muted | `#706e7a` |
| surface | `#f7f6f9` |
| raised | `#fbfbfc` |
| sunken | `#ebe8f0` |
| accent | `#4d2d76` |
| accent_text | `#4d2d76` |
| accent_soft | `rgba(77, 45, 118, 0.12)` |
| on_accent | `#ffffff` |
| border | `rgba(90, 88, 101, 0.28)` |
| success | `#157347` |
| danger | `#a02828` |
| warning | `#8c5c0a` |

Contrast: {'ink_on_surface': 15.78, 'muted_on_surface': 4.64, 'on_accent_on_accent': 10.76, 'accent_text_on_surface': 9.99, 'accent_fill_is_decorative': True}

## Workflows

| workflow | evidence | new site |
|---|---|---|
| browse_listing | 2 page(s) render a long list: ['/2026/10/python-3152-31410-31318-31216-31118/', '/2026/11/ | a filterable archive of the magazine's own stories |
| refine_by_category | 5 sibling routes share the prefix '/2026/': /2026/10/python-3151-3149-31317/, /2026/10/pyt | filter chips that narrow the archive to one subject |
| faq_toggle | 2 question-shaped toggle(s) and 5 disclosure widget(s) observed | expandable questions on the about and contact pages |

## Pages

| route | role | title | sections |
|---|---|---|---|
| `/` | Latest | Longform & Co. — Fewer stories, told properly. | hero, articles, newsletter |
| `/stories/` | Stories | All stories | articles |
| `/topics/` | Topics | Topics | topics |
| `/about/` | About | About | split, stats, newsletter |
| `/stories/last-mile-delivery-app/` | Cities | The last mile of the delivery app | article, pager |
| `/stories/library-that-lent-tools/` | Communities | A library that lent tools, then trust | article, pager |
| `/stories/power-cut-and-uptime/` | Infrastructure | What a power cut teaches about uptime | article, pager |
| `/stories/rewrite-the-terms/` | Policy | Nobody reads the terms, so rewrite them | article, pager |
| `/topics/cities/` | Cities | Cities | articles, cta |
| `/topics/communities/` | Communities | Communities | articles, cta |
| `/topics/infrastructure/` | Infrastructure | Infrastructure | articles, cta |

## New design decisions

- **colour** — New brand accent at hue 266° (#4d2d76), shifted 26° from the reference's emphasis colour. _Inspired by: reference accent colour._
- **colour** — Neutral surfaces and ink are re-derived from the new accent, not copied from the reference. _Inspired by: reference surface colour._
- **typography** — Modular type scale from a 16px body size at a 1.25 ratio, with a variable display size. _Inspired by: reference type scale._
- **shape** — 9px corner radius, derived from the reference's corner samples. _Inspired by: 3 measured radius value(s)._
- **information architecture** — 11 pages with flat top-level navigation and a single shared header/footer. _Inspired by: reference primary menu with 4 item(s) and 4 unresolved destination(s)._
- **content** — Original editorial website copy written for a new brand in this category. _Inspired by: reference page roles and section order (not its text)._
- **interaction** — Search, filters, sorting, a local bag, a reading list, expandable questions and validated forms are implemented in the client against the new site's own data. _Inspired by: observed controls and listings._

## Assumptions

- The reference's category, page roles and design tokens are inferred from measured structure, not from a claim the reference makes about itself.
- Where the reference's backend behaviour was unobservable, the new site implements the client-side half only and says so in the interface.
- All editorial website catalogue data, prices, quotes and names are sample content written for this site; they describe no real product, person or transaction.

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
