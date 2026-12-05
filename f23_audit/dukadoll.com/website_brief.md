# Generation brief: Mallow & Thread (34e9b9c41430057c)

- reference: `https://dukadoll.com/`
- reference category: **storefront** (inferred, confidence 0.74)
- new brand: **Mallow & Thread** — Small dolls, made to be kept.
- pages: 16

## Category signals

| signal | weight | matched | basis |
|---|---|---|---|
| individual products are nested under a catalogue prefix | 4 | `3 product routes: ['/products/doll-bedding', '/products/doll` | observed |
| a builder route lets visitors assemble a product | 2 | `builder route(s): ['/customize']` | observed |
| product routes | 1 | `products` | observed |

## Reference design language (measured)

- accent: `#23152d` (observed)
- surface: `#f7f5f9`
- type character: serif · body Nonepx · largest Nonepx
- radii: [12.0, 16.0, 17.0, 18.0, 20.0] · breakpoints: ['(max-width: 1050px)', '(max-width: 340px)', '(max-width: 360px)', '(max-width: 410px)', '(max-width: 430px)', '(max-width: 520px)']

## New design system (derived, contrast checked)

| role | value |
|---|---|
| ink | `#231a2c` |
| muted | `#746e7a` |
| surface | `#f8f6f9` |
| raised | `#fcfbfc` |
| sunken | `#eee8f0` |
| accent | `#6e2d76` |
| accent_text | `#6e2d76` |
| accent_soft | `rgba(110, 45, 118, 0.12)` |
| on_accent | `#ffffff` |
| border | `rgba(95, 88, 101, 0.28)` |
| success | `#157347` |
| danger | `#a02828` |
| warning | `#8c5c0a` |

Contrast: {'ink_on_surface': 15.56, 'muted_on_surface': 4.59, 'on_accent_on_accent': 9.13, 'accent_text_on_surface': 8.5, 'accent_fill_is_decorative': True}

## Workflows

| workflow | evidence | new site |
|---|---|---|
| refine_by_category | 3 sibling routes share the prefix '/products/': /products/doll-bedding, /products/doll-clo | filter chips that narrow the catalogue to one shelf |

## Pages

| route | role | title | sections |
|---|---|---|---|
| `/` | Home | Mallow & Thread — Small dolls, made to be kept. | hero, collections, products, steps, quotes, split, cta |
| `/catalogue/` | Shop | The whole collection | products, faq |
| `/collections/dolls/` | Dolls | Dolls | products, cta |
| `/collections/wardrobe/` | Wardrobe | Wardrobe | products, cta |
| `/collections/keepsake-boxes/` | Keepsake boxes | Keepsake boxes | products, cta |
| `/catalogue/the-keepsake-box/` | The Keepsake Box | The Keepsake Box | product |
| `/catalogue/little-treasures-case/` | Little Treasures Case | Little Treasures Case | product |
| `/catalogue/bow-button-set/` | Bow & Button Set | Bow & Button Set | product |
| `/catalogue/mila-in-the-meadow/` | Mila in the Meadow | Mila in the Meadow | product |
| `/catalogue/nori-the-night-owl/` | Nori the Night Owl | Nori the Night Owl | product |
| `/catalogue/poppy-patchwork/` | Poppy Patchwork | Poppy Patchwork | product |
| `/catalogue/sunday-pinafore/` | Sunday Pinafore | Sunday Pinafore | product |
| `/catalogue/ribbon-trim-cardigan/` | Ribbon-Trim Cardigan | Ribbon-Trim Cardigan | product |
| `/catalogue/star-print-pyjamas/` | Star-Print Pyjamas | Star-Print Pyjamas | product |
| `/about/` | Atelier | A small workshop for small worlds | split, stats, features, cta |
| `/contact/` | Contact | Write to the atelier | contact, faq |

## New design decisions

- **colour** — New brand accent at hue 293° (#6e2d76), shifted 18° from the reference's emphasis colour. _Inspired by: reference accent colour._
- **colour** — Neutral surfaces and ink are re-derived from the new accent, not copied from the reference. _Inspired by: reference surface colour._
- **typography** — Modular type scale from a 16px body size at a 1.25 ratio, with a variable display size. _Inspired by: reference type scale._
- **shape** — 18px corner radius, derived from the reference's corner samples. _Inspired by: 14 measured radius value(s)._
- **information architecture** — 16 pages with flat top-level navigation and a single shared header/footer. _Inspired by: reference primary menu with 8 item(s) and 2 unresolved destination(s)._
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
