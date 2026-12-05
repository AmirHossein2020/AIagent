# Architecture decision

- Architecture: **full_stack**
- State: **decided**
- Rule: R2_OBSERVED_WRITES
- Confidence: 0.85
- Executable: yes
- Generation route: `full_stack_website`

## Rationale

an authoring control was observed, so the generated product must store what it writes: post

## Required capabilities

- cap.inventory_management

## Backend scope

- Resources: post
- Write operations: post.create
- Explicitly excluded:
  - arrange shipping (not approved; a cart approval does not authorise it)
  - process a payment (not approved; a cart approval does not authorise it)
  - store authored content (not approved)

## Assumptions

None approved.

## Reversal conditions

- the plan is re-inspected and the cited evidence no longer exists
