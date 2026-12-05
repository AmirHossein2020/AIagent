# Generation brief: Wellspring Foundation (9ed81463fade8251)

- reference: `https://www.python.org/`
- reference category: **organisation website** (inferred, confidence 0.67)
- new brand: **Wellspring Foundation** — Small grants, long relationships.
- pages: 4

## Category signals

| signal | weight | matched | basis |
|---|---|---|---|
| site purpose is content or form led | 2 | `content_site` | observed |
| organisation routes | 2 | `about` | observed |
| organisation navigation | 2 | `community` | observed |

Inferred focus: **community** (inferred, confidence 0.55) — 3 vocabulary match(es) for community: ['community', 'job', 'foundation']

## Reference design language (measured)

- accent: `#999999` (observed)
- surface: `#ffffff`
- type character: serif · body Nonepx · largest Nonepx
- radii: [6.0, 8.0] · breakpoints: ['(max-width: 24.9375em)', '(max-width: 30em)', '(min-width: 25em)', '(min-width: 30em)', '(min-width: 32.5em)', '(min-width: 39.9375em) and (max-width: 58.75em)']

## New design system (derived, contrast checked)

| role | value |
|---|---|
| ink | `#312625` |
| muted | `#766f6e` |
| surface | `#fcf9f8` |
| raised | `#fefcfc` |
| sunken | `#f8efec` |
| accent | `#ab6041` |
| accent_text | `#a05a3d` |
| accent_soft | `rgba(171, 96, 65, 0.12)` |
| on_accent | `#ffffff` |
| border | `rgba(106, 97, 96, 0.28)` |
| success | `#157347` |
| danger | `#a02828` |
| warning | `#8c5c0a` |

Contrast: {'ink_on_surface': 13.97, 'muted_on_surface': 4.7, 'on_accent_on_accent': 4.69, 'accent_text_on_surface': 4.98, 'accent_fill_is_decorative': True}

## Workflows

| workflow | evidence | new site |
|---|---|---|
| browse_listing | 1 page(s) render a long list: ['/jobs/'] | a programme overview page with its own sections |
| search | 16 search control(s), e.g. 'Search This Site' | not implemented — the reference did not expose this behaviour clearly enough to reproduce |
| newsletter | 1 email control(s), e.g. 'Email:' | a validated email field that confirms in the page |
| contact_form | 1 free-text control(s), e.g. 'Username:' | a contact form with client-side validation and an in-page confirmation |

## Pages

| route | role | title | sections |
|---|---|---|---|
| `/` | Home | Wellspring Foundation — Small grants, long relationships. | hero, stats, features, quotes, cta |
| `/programmes/` | Programmes | Programmes | steps, features, faq, cta |
| `/about/` | About | About | split, stats, faq |
| `/contact/` | Contact | Contact | contact, newsletter |

## New design decisions

- **colour** — New brand accent at hue 18° (#bc6f4e), shifted 18° from the reference's emphasis colour. _Inspired by: reference accent colour._
- **colour** — Neutral surfaces and ink are re-derived from the new accent, not copied from the reference. _Inspired by: reference surface colour._
- **typography** — Modular type scale from a 16px body size at a 1.25 ratio, with a variable display size. _Inspired by: reference type scale._
- **shape** — 7px corner radius, derived from the reference's corner samples. _Inspired by: 2 measured radius value(s)._
- **information architecture** — 4 pages with flat top-level navigation and a single shared header/footer. _Inspired by: reference primary menu with 4 item(s) and 21 unresolved destination(s)._
- **content** — Original organisation website copy written for a new brand in this category. _Inspired by: reference page roles and section order (not its text)._
- **content focus** — An independent community grants site, with its own programmes, figures and questions. _Inspired by: 3 vocabulary match(es) for community: ['community', 'job', 'foundation']._
- **interaction** — Search, filters, sorting, a local bag, a reading list, expandable questions and validated forms are implemented in the client against the new site's own data. _Inspired by: observed controls and listings._

## Assumptions

- The reference's category, page roles and design tokens are inferred from measured structure, not from a claim the reference makes about itself.
- Where the reference's backend behaviour was unobservable, the new site implements the client-side half only and says so in the interface.
- All organisation website catalogue data, prices, quotes and names are sample content written for this site; they describe no real product, person or transaction.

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
