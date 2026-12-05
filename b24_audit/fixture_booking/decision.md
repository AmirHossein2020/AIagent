# Architecture decision

- Architecture: **full_stack**
- State: **decided**
- Rule: R2_OBSERVED_WRITES
- Confidence: 0.85
- Executable: yes
- Generation route: `full_stack_website`

## Rationale

an authoring control was observed, so the generated product must store what it writes: booking

## Required capabilities

- cap.inventory_management

## Backend scope

- Resources: booking
- Write operations: booking.create
- Explicitly excluded:
  - arrange shipping (not approved; a cart approval does not authorise it)
  - process a payment (not approved; a cart approval does not authorise it)

## Assumptions

None approved.

## Reversal conditions

- the plan is re-inspected and the cited evidence no longer exists
