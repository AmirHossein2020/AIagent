# Generation brief: The Lantern Shelf (22650b00ece61a0c)

- reference: `https://example.test/`
- reference category: **storefront** (inferred, confidence 0.82)
- new brand: **The Lantern Shelf** — A small shop with a long reading list.
- pages: 13

## Category signals

| signal | weight | matched | basis |
|---|---|---|---|
| storefront routes | 2 | `Shop` | observed |
| most pages carry a long uniform listing | 2 | `row counts [40]` | observed |

## Reference design language (measured)

- accent: `#3355cc` (observed)
- surface: `#ffffff`
- type character: serif · body Nonepx · largest Nonepx
- radii: [8.0] · breakpoints: ['(min-width: 40em)']

## New design system (derived, contrast checked)

| role | value |
|---|---|
| ink | `#1e1b3c` |
| muted | `#716f85` |
| surface | `#f8f7fd` |
| raised | `#fcfbfe` |
| sunken | `#ece9fa` |
| accent | `#5333cc` |
| accent_text | `#5333cc` |
| accent_soft | `rgba(83, 51, 204, 0.12)` |
| on_accent | `#ffffff` |
| border | `rgba(91, 89, 114, 0.28)` |
| success | `#157347` |
| danger | `#a02828` |
| warning | `#8c5c0a` |

Contrast: {'ink_on_surface': 15.43, 'muted_on_surface': 4.57, 'on_accent_on_accent': 7.74, 'accent_text_on_surface': 7.27, 'accent_fill_is_decorative': True}

## Workflows

| workflow | evidence | new site |
|---|---|---|
| browse_listing | 1 page(s) render a long list: ['/'] | a searchable, filterable catalogue of the shop's own titles |

## Pages

| route | role | title | sections |
|---|---|---|---|
| `/` | Home | The Lantern Shelf — A small shop with a long reading list. | hero, products, steps, quotes, cta |
| `/catalogue/` | Catalogue | The shelves | products, faq |
| `/about/` | About | About the shop | split, stats, features, cta |
| `/contact/` | Contact | Contact | contact, faq |
| `/catalogue/salt-roads-of-the-north/` | Salt Roads of the North | Salt Roads of the North | product |
| `/catalogue/a-quiet-kind-of-evidence/` | A Quiet Kind of Evidence | A Quiet Kind of Evidence | product |
| `/catalogue/bread-salt-patience/` | Bread, Salt, Patience | Bread, Salt, Patience | product |
| `/catalogue/small-rooms-good-light/` | Small Rooms, Good Light | Small Rooms, Good Light | product |
| `/catalogue/the-lighthouse-keeper-s-almanac/` | The Lighthouse Keeper's Almanac | The Lighthouse Keeper's Almanac | product |
| `/catalogue/everything-we-told-the-river/` | Everything We Told the River | Everything We Told the River | product |
| `/catalogue/field-notes-on-walking/` | Field Notes on Walking | Field Notes on Walking | product |
| `/catalogue/the-understudy-s-alibi/` | The Understudy's Alibi | The Understudy's Alibi | product |
| `/catalogue/the-cartographer-s-ledger/` | The Cartographer's Ledger | The Cartographer's Ledger | product |

## New design decisions

- **colour** — New brand accent at hue 253° (#5333cc), shifted 26° from the reference's emphasis colour. _Inspired by: reference accent colour._
- **colour** — Neutral surfaces and ink are re-derived from the new accent, not copied from the reference. _Inspired by: reference surface colour._
- **typography** — Modular type scale from a 16px body size at a 1.25 ratio, with a variable display size. _Inspired by: reference type scale._
- **shape** — 8px corner radius, derived from the reference's corner samples. _Inspired by: 1 measured radius value(s)._
- **information architecture** — 13 pages with flat top-level navigation and a single shared header/footer. _Inspired by: reference primary menu with 1 item(s) and 0 unresolved destination(s)._
- **content** — Original storefront copy written for a new brand in this category. _Inspired by: reference page roles and section order (not its text)._
- **interaction** — Search, filters, sorting, a local bag, a reading list, expandable questions and validated forms are implemented in the client against the new site's own data. _Inspired by: observed controls and listings._

## Assumptions

- The reference's category, page roles and design tokens are inferred from measured structure, not from a claim the reference makes about itself.
- Where the reference's backend behaviour was unobservable, the new site implements the client-side half only and says so in the interface.
- All storefront catalogue data, prices, quotes and names are sample content written for this site; they describe no real product, person or transaction.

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
