# Semantic analysis

- Source: https://www.python.org/
- Plan: wplan-4f80ee0b2958 (1.0)
- Version: 1.0 (site_semantics/1.0)
- Findings: 12 (5 observed, 1 strongly inferred, 0 requirements, 6 unsupported)

## Inspection sufficiency

- Status: **partial**
- Pages visited: 8
- Destinations not inspected: 168
- Coverage: 0.045
- Absence may be concluded: no
- 168 discovered destination(s) were not inspected (cross_origin, depth, page_limit)

## Intent

- booking: no
- cart_affordance: no
- commerce: no
- editorial: no

## Entities

| Entity | Classification | Confidence | Groups | Fields |
| --- | --- | --- | --- | --- |
| account | STRONGLY_INFERRED | 0.78 | catalogue_family, listing_shape | 0 |

- **account** — 2 independent signal groups agree (routes, listing_shape)

## Relationships

None.

## Capabilities

| Capability | Kind | Classification | Confidence | Assumption |
| --- | --- | --- | --- | --- |
| cap.account_authentication | affordance | OBSERVED | 1.0 |  |
| cap.account_persistence | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.browse_listing | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.catalog_routes | affordance | UNKNOWN_UNSUPPORTED | 0.0 |  |
| cap.form_submission | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.newsletter_delivery | requirement | UNKNOWN_UNSUPPORTED | 0.0 | unsupported |
| cap.newsletter_signup | affordance | OBSERVED | 1.0 |  |
| cap.search | affordance | OBSERVED | 1.0 |  |

### Explanations

- **cap.account_authentication** — a control or form was recorded by the inspection; its effect was not exercised
- **cap.account_persistence** — a sign-in control was observed, but nothing showed per-account data, so no account storage is claimed
- **cap.browse_listing** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.catalog_routes** — only one signal group matched and it is not a specific element, so this stays unsupported
- **cap.form_submission** — forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown
- **cap.newsletter_delivery** — a signup field was observed, but no delivery integration is visible from the page; the reconstruction must not claim one
- **cap.newsletter_signup** — a control or form was recorded by the inspection; its effect was not exercised
- **cap.search** — a control or form was recorded by the inspection; its effect was not exercised

## Workflows

### browse a listing (complete)

1. listing `/about/` — observed

a page renders a long, repeated list of items

### subscribe to a newsletter (partial)

1. enter email `/accounts/signup/` — observed
2. confirm `—` — not inspected

a signup field was observed; delivery is not visible from the page

### search the site (complete)

1. search `https://www.python.org/search/` — observed

a search affordance is present

## Unknowns

| Scope | Capability | Conclusive | Explanation |
| --- | --- | --- | --- |
| affordance | cap.add_to_cart | no | the 'add an item to a basket' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.availability_query | no | the 'ask about availability' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.browse_listing | no | only one signal group matched and it is not a specific element, so this stays unsupported Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisite… |
| affordance | cap.catalog_routes | no | only one signal group matched and it is not a specific element, so this stays unsupported Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisite… |
| affordance | cap.cms_authoring | no | the 'author content' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.contact_form | no | the 'send a contact message' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| affordance | cap.user_content_write | no | the 'submit visitor content' affordance was not found in the inspected pages Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| intent | cap.availability_query | no | no availability or reservation affordance was observed Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| intent | cap.commerce_entry | no | no purchase journey was observed Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in an unvisited area. |
| requirement | cap.account_persistence | no | a sign-in control was observed, but nothing showed per-account data, so no account storage is claimed Absence is not concluded: the inspection did not cover the whole site, so the feature may exist in… |
| requirement | cap.form_submission | no | forms were described from the DOM and never submitted, so validation behaviour and any server effect are unknown Absence is not concluded: the inspection did not cover the whole site, so the feature m… |
| requirement | cap.newsletter_delivery | no | a signup field was observed, but no delivery integration is visible from the page; the reconstruction must not claim one Absence is not concluded: the inspection did not cover the whole site, so the f… |

## Methods

- **absence**: absence is concluded only when inspection sufficiency allows it
- **evidence**: every finding cites recorded inspection evidence; element evidence is confidence 1.0
- **inference**: two independent signal groups are required; one group stays unsupported
- **requirements**: unobserved behaviour is a product requirement and needs explicit approval
- **vision**: roles are deterministic; no model was consulted
