# Semantic analysis

- Source: https://simonwillison.net/
- Plan: wplan-808e80f48581 (1.0)
- Version: 1.0 (site_semantics/1.0)
- Findings: 6 (3 observed, 1 strongly inferred, 0 requirements, 2 unsupported)

## Inspection sufficiency

- Status: **partial**
- Pages visited: 7
- Destinations not inspected: 190
- Coverage: 0.036
- Absence may be concluded: no
- 190 discovered destination(s) were not inspected (binary, cross_origin, depth, page_limit)

## Intent

- booking: no
- cart_affordance: no
- commerce: no
- editorial: no

## Entities

| Entity | Classification | Confidence | Groups | Fields |
| --- | --- | --- | --- | --- |
| newsletter | STRONGLY_INFERRED | 0.78 | catalogue_family, listing_shape | 0 |

- **newsletter** — 2 independent signal groups agree (routes, listing_shape)

## Relationships

None.

## Capabilities

| Capability | Kind | Classification | Confidence | Assumption |
| --- | --- | --- | --- | --- |
| cap.browse_listing | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.form_submission | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.search | affordance | OBSERVED | 1.0 |  |

### Explanations

- **cap.browse_listing** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.form_submission** — forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown
- **cap.search** — a control or form was recorded by the inspection; its effect was not exercised

## Workflows

### browse a listing (complete)

1. listing `/about/` — observed

a page renders a long, repeated list of items

### search the site (complete)

1. search `https://simonwillison.net/search/` — observed

a search affordance is present

## Unknowns

| Scope | Capability | Conclusive | Explanation |
| --- | --- | --- | --- |
| affordance | cap.account_authentication | no | the 'sign in' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.add_to_cart | no | the 'add an item to a basket' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.availability_query | no | the 'ask about availability' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.browse_listing | no | only one signal group matched and it is not a specific element, so this stays unsupported Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisite… |
| affordance | cap.cms_authoring | no | the 'author content' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.contact_form | no | the 'send a contact message' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.newsletter_signup | no | the 'subscribe to a newsletter' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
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
