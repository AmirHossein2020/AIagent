# Generation brief: Wellspring Foundation (ab0bd378336c2881)

- reference: `https://www.mozilla.org/`
- reference category: **organisation website** (inferred, confidence 0.71)
- new brand: **Wellspring Foundation** — Small grants, long relationships.
- pages: 4

## Category signals

| signal | weight | matched | basis |
|---|---|---|---|
| site purpose is content or form led | 2 | `form_site` | observed |
| organisation routes | 2 | `About` | observed |
| organisation navigation | 2 | `About us` | observed |
| mission or welcome headings | 1 | `Welcome` | observed |

Inferred focus: **technology** (inferred, confidence 0.55) — 4 vocabulary match(es) for technology: ['privacy', 'product', 'internet', 'api']

## Reference design language (measured)

- accent: `#000000` (observed)
- surface: `#ffffff`
- type character: serif · body Nonepx · largest Nonepx
- radii: [4.0, 16.0] · breakpoints: ['(forced-colors)', '(max-width: 400px)', '(max-width: 400px) and (min-width: 768px)', '(max-width: 768px)', '(max-width: 768px) and (prefers-reduced-motion: reduce)', '(min-height: 600px)']

## New design system (derived, contrast checked)

| role | value |
|---|---|
| ink | `#241e1f` |
| muted | `#757071` |
| surface | `#faf7f7` |
| raised | `#fdfbfb` |
| sunken | `#f1eae9` |
| accent | `#76432d` |
| accent_text | `#76432d` |
| accent_soft | `rgba(118, 67, 45, 0.12)` |
| on_accent | `#ffffff` |
| border | `rgba(96, 91, 91, 0.28)` |
| success | `#157347` |
| danger | `#a02828` |
| warning | `#8c5c0a` |

Contrast: {'ink_on_surface': 15.39, 'muted_on_surface': 4.57, 'on_accent_on_accent': 8.04, 'accent_text_on_surface': 7.55, 'accent_fill_is_decorative': True}

## Workflows

| workflow | evidence | new site |
|---|---|---|
| browse_listing | 1 page(s) render a long list: ['/'] | a programme overview page with its own sections |
| newsletter | 2 email control(s), e.g. 'Your email address:' | a validated email field that confirms in the page |
| faq_toggle | 5 question-shaped toggle(s) and 6 disclosure widget(s) observed | expandable questions on the programmes and about pages |
| language_switch | 4 language control(s) observed on every inspected page | not implemented — The reference offered a language selector. A single-language site does not claim to translate, so no language control is rendered. |

## Pages

| route | role | title | sections |
|---|---|---|---|
| `/` | Home | Wellspring Foundation — Small grants, long relationships. | hero, stats, features, quotes, cta |
| `/programmes/` | Funding | Funding | steps, features, faq, cta |
| `/about/` | About | About | split, stats, faq |
| `/contact/` | Contact | Contact | contact, newsletter |

## New design decisions

- **colour** — New brand accent at hue 18° (#76432d), shifted 18° from the reference's emphasis colour. _Inspired by: reference accent colour._
- **colour** — Neutral surfaces and ink are re-derived from the new accent, not copied from the reference. _Inspired by: reference surface colour._
- **typography** — Modular type scale from a 16px body size at a 1.25 ratio, with a variable display size. _Inspired by: reference type scale._
- **shape** — 10px corner radius, derived from the reference's corner samples. _Inspired by: 2 measured radius value(s)._
- **information architecture** — 4 pages with flat top-level navigation and a single shared header/footer. _Inspired by: reference primary menu with 10 item(s) and 15 unresolved destination(s)._
- **content** — Original organisation website copy written for a new brand in this category. _Inspired by: reference page roles and section order (not its text)._
- **content focus** — An independent public-interest technology site, with its own programmes, figures and questions. _Inspired by: 4 vocabulary match(es) for technology: ['privacy', 'product', 'internet', 'api']._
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
