# Semantic analysis

- Source: http://127.0.0.1:14285
- Plan: wplan-0dc3c555a632 (1.0)
- Version: 1.0 (site_semantics/1.0)
- Findings: 6 (2 observed, 1 strongly inferred, 0 requirements, 3 unsupported)

## Inspection sufficiency

- Status: **sufficient**
- Pages visited: 4
- Destinations not inspected: 0
- Coverage: 1.0
- Absence may be concluded: yes

## Intent

- booking: no
- cart_affordance: no
- commerce: no
- editorial: no

## Entities

| Entity | Classification | Confidence | Groups | Fields |
| --- | --- | --- | --- | --- |
| member | STRONGLY_INFERRED | 0.84 | catalogue_family, catalogue_routes, listing_shape | 2 |

- **member** — 2 independent signal groups agree (routes, listing_shape)

## Relationships

None.

## Capabilities

| Capability | Kind | Classification | Confidence | Assumption |
| --- | --- | --- | --- | --- |
| cap.browse_listing | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.catalog_routes | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.form_submission | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.inventory_management | affordance | OBSERVED | 1.0 |  |

### Explanations

- **cap.browse_listing** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.catalog_routes** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.form_submission** — forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown
- **cap.inventory_management** — an authoring control was recorded on a page of this family; what it writes to was not exercised

## Workflows

### browse a listing (complete)

1. listing `/dashboard/` — observed

a page renders a long, repeated list of items

## Unknowns

| Scope | Capability | Conclusive | Explanation |
| --- | --- | --- | --- |
| affordance | cap.account_authentication | yes | the 'sign in' affordance was not found in the inspected pages |
| affordance | cap.add_to_cart | yes | the 'add an item to a basket' affordance was not found in the inspected pages |
| affordance | cap.availability_query | yes | the 'ask about availability' affordance was not found in the inspected pages |
| affordance | cap.browse_listing | yes | only one signal group matched and it is not a specific element, so this stays unsupported |
| affordance | cap.catalog_routes | yes | only one signal group matched and it is not a specific element, so this stays unsupported |
| affordance | cap.cms_authoring | yes | the 'author content' affordance was not found in the inspected pages |
| affordance | cap.contact_form | yes | the 'send a contact message' affordance was not found in the inspected pages |
| affordance | cap.newsletter_signup | yes | the 'subscribe to a newsletter' affordance was not found in the inspected pages |
| affordance | cap.search | yes | the 'search' affordance was not found in the inspected pages |
| affordance | cap.user_content_write | yes | the 'submit visitor content' affordance was not found in the inspected pages |
| intent | cap.availability_query | yes | no availability or reservation affordance was observed |
| intent | cap.commerce_entry | yes | no purchase journey was observed |
| requirement | cap.form_submission | yes | forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown |

## Methods

- **absence**: absence is concluded only when inspection sufficiency allows it
- **evidence**: every finding cites recorded inspection evidence; element evidence is confidence 1.0
- **inference**: two independent signal groups are required; one group stays unsupported
- **requirements**: unobserved behaviour is a product requirement and needs explicit approval
- **vision**: roles are deterministic; no model was consulted
