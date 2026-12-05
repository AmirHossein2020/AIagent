# Semantic analysis

- Source: https://example.test/
- Plan: wplan-98a065d15228 (1.0)
- Version: 1.0 (site_semantics/1.0)
- Findings: 9 (3 observed, 1 strongly inferred, 1 requirements, 4 unsupported)

## Inspection sufficiency

- Status: **partial**
- Pages visited: 3
- Destinations not inspected: 0
- Coverage: 1.0
- Absence may be concluded: no

## Intent

- booking: no
- cart_affordance: no
- commerce: no
- editorial: no

## Entities

| Entity | Classification | Confidence | Groups | Fields |
| --- | --- | --- | --- | --- |
| post | STRONGLY_INFERRED | 0.84 | catalogue_family, catalogue_routes, listing_shape | 3 |

- **post** — 2 independent signal groups agree (routes, listing_shape)

## Relationships

None.

## Capabilities

| Capability | Kind | Classification | Confidence | Assumption |
| --- | --- | --- | --- | --- |
| cap.browse_listing | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.catalog_routes | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.cms_authoring | affordance | OBSERVED | 1.0 |  |
| cap.cms_persistence | requirement | ESSENTIAL_PRODUCT_REQUIREMENT | 0.5 | unapproved |
| cap.form_submission | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.inventory_management | affordance | OBSERVED | 1.0 |  |

### Explanations

- **cap.browse_listing** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.catalog_routes** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.cms_authoring** — a control or form was recorded by the inspection; its effect was not exercised
- **cap.cms_persistence** — an authoring control was observed; storing authored content is a product requirement, not an observation; no approved assumption permits it
- **cap.form_submission** — forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown
- **cap.inventory_management** — an authoring control was recorded on a page of this family; what it writes to was not exercised

## Workflows

### browse a listing (complete)

1. listing `/posts/` — observed

a page renders a long, repeated list of items

### author and publish content (partial)

1. author `/posts/new/` — observed
2. publish `—` — not inspected

an authoring control was observed; publishing was not exercised

## Unknowns

| Scope | Capability | Conclusive | Explanation |
| --- | --- | --- | --- |
| affordance | cap.account_authentication | no | the 'sign in' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.add_to_cart | no | the 'add an item to a basket' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.availability_query | no | the 'ask about availability' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.browse_listing | no | only one signal group matched and it is not a specific element, so this stays unsupported Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisite… |
| affordance | cap.catalog_routes | no | only one signal group matched and it is not a specific element, so this stays unsupported Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisite… |
| affordance | cap.contact_form | no | the 'send a contact message' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.newsletter_signup | no | the 'subscribe to a newsletter' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.search | no | the 'search' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.user_content_write | no | the 'submit visitor content' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| intent | cap.availability_query | no | no availability or reservation affordance was observed Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| intent | cap.commerce_entry | no | no purchase journey was observed Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| requirement | cap.form_submission | no | forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown Absence is not concluded: the inspection did not cover the whole site, so the feature m… |

## Methods

- **absence**: absence is concluded only when inspection sufficiency allows it
- **evidence**: every finding cites recorded inspection evidence; element evidence is confidence 1.0
- **inference**: two independent signal groups are required; one group stays unsupported
- **requirements**: unobserved behaviour is a product requirement and needs explicit approval
- **vision**: roles are deterministic; no model was consulted
