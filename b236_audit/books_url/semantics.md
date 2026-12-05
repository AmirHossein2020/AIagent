# Semantic analysis

- Source: https://books.toscrape.com/
- Plan: wplan-7492e6d88dbc (1.0)
- Version: 1.0 (site_semantics/1.0)
- Findings: 12 (2 observed, 1 strongly inferred, 2 requirements, 7 unsupported)

## Inspection sufficiency

- Status: **partial**
- Pages visited: 8
- Destinations not inspected: 251
- Coverage: 0.031
- Absence may be concluded: no
- 251 discovered destination(s) were not inspected (depth, page_limit)

## Intent

- booking: no
- cart_affordance: yes
- commerce: yes
- editorial: no

## Entities

| Entity | Classification | Confidence | Groups | Fields |
| --- | --- | --- | --- | --- |
| catalogue | STRONGLY_INFERRED | 0.78 | catalogue_family, listing_shape | 0 |

- **catalogue** — 2 independent signal groups agree (routes, listing_shape)

## Relationships

None.

## Capabilities

| Capability | Kind | Classification | Confidence | Assumption |
| --- | --- | --- | --- | --- |
| cap.add_to_cart | affordance | OBSERVED | 1.0 |  |
| cap.browse_listing | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.cart_state | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.catalog_routes | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.form_submission | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.order_creation | requirement | ESSENTIAL_PRODUCT_REQUIREMENT | 0.5 | unapproved |
| cap.payment_processing | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.persistent_cart | requirement | ESSENTIAL_PRODUCT_REQUIREMENT | 0.5 | unapproved |
| cap.shipping_integration | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |

### Explanations

- **cap.add_to_cart** — a control or form was recorded by the inspection; its effect was not exercised
- **cap.browse_listing** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.cart_state** — no basket state was observable: the inspection never added an item, so whether a cart survives a page load or a visit is unknown
- **cap.catalog_routes** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.form_submission** — forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown
- **cap.order_creation** — the reference exposes a purchase journey, but its basket and orders were never exercised; keeping a cart and recording an order is a product requirement; no approved assumption permits it
- **cap.payment_processing** — nothing on the inspected pages shows a payment or shipping integration; authorising a cart does not authorise either; no approved assumption permits it, and it is out of scope for this product
- **cap.persistent_cart** — the reference exposes a purchase journey, but its basket and orders were never exercised; keeping a cart and recording an order is a product requirement; no approved assumption permits it
- **cap.shipping_integration** — nothing on the inspected pages shows a payment or shipping integration; authorising a cart does not authorise either; no approved assumption permits it, and it is out of scope for this product

## Workflows

### browse a listing (complete)

1. listing `/catalogue/category/books_1/index.html` — observed

a page renders a long, repeated list of items

### purchase an item (partial)

1. product `/catalogue/category/books_1/index.html` — observed
2. basket `—` — not inspected
3. checkout `—` — not inspected

the reference exposes a purchase entry point; later steps depend on pages this inspection did not visit

## Unknowns

| Scope | Capability | Conclusive | Explanation |
| --- | --- | --- | --- |
| affordance | cap.account_authentication | no | the 'sign in' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.availability_query | no | the 'ask about availability' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.browse_listing | no | only one signal group matched and it is not a specific element, so this stays unsupported Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisite… |
| affordance | cap.catalog_routes | no | only one signal group matched and it is not a specific element, so this stays unsupported Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisite… |
| affordance | cap.cms_authoring | no | the 'author content' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.contact_form | no | the 'send a contact message' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.newsletter_signup | no | the 'subscribe to a newsletter' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.search | no | the 'search' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.user_content_write | no | the 'submit visitor content' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| intent | cap.availability_query | no | no availability or reservation affordance was observed Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| requirement | cap.cart_state | no | no basket state was observable: the inspection never added an item, so whether a cart survives a page load or a visit is unknown Absence is not concluded: the inspection did not cover the whole site, … |
| requirement | cap.form_submission | no | forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown Absence is not concluded: the inspection did not cover the whole site, so the feature m… |
| requirement | cap.payment_processing | no | nothing on the inspected pages shows a payment or shipping integration; authorising a cart does not authorise either; no approved assumption permits it, and it is out of scope for this product Absence… |
| requirement | cap.shipping_integration | no | nothing on the inspected pages shows a payment or shipping integration; authorising a cart does not authorise either; no approved assumption permits it, and it is out of scope for this product Absence… |

## Methods

- **absence**: absence is concluded only when inspection sufficiency allows it
- **evidence**: every finding cites recorded inspection evidence; element evidence is confidence 1.0
- **inference**: two independent signal groups are required; one group stays unsupported
- **requirements**: unobserved behaviour is a product requirement and needs explicit approval
- **vision**: roles are deterministic; no model was consulted
