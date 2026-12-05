# Semantic analysis

- Source: https://example.test/
- Plan: wplan-ec4acf365328 (1.0)
- Version: 1.0 (site_semantics/1.0)
- Findings: 2 (1 observed, 0 strongly inferred, 0 requirements, 1 unsupported)

## Inspection sufficiency

- Status: **insufficient**
- Pages visited: 1
- Destinations not inspected: 0
- Coverage: 1.0
- Absence may be concluded: no
- only 1 page(s) were inspected

## Intent

- booking: no
- cart_affordance: no
- commerce: no
- editorial: no

## Entities

None. No route family was supported by a second signal group.

## Relationships

None.

## Capabilities

| Capability | Kind | Classification | Confidence | Assumption |
| --- | --- | --- | --- | --- |
| cap.browse_listing | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |

### Explanations

- **cap.browse_listing** — only one signal group matched and it is not a specific element, so this stays unsupported

## Workflows

### browse a listing (complete)

1. listing `/` — observed

a page renders a long, repeated list of items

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
| affordance | cap.search | no | the 'search' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.user_content_write | no | the 'submit visitor content' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| intent | cap.availability_query | no | no availability or reservation affordance was observed Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| intent | cap.commerce_entry | no | no purchase journey was observed Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |

## Methods

- **absence**: absence is concluded only when inspection sufficiency allows it
- **evidence**: every finding cites recorded inspection evidence; element evidence is confidence 1.0
- **inference**: two independent signal groups are required; one group stays unsupported
- **requirements**: unobserved behaviour is a product requirement and needs explicit approval
- **vision**: roles are deterministic; no model was consulted
