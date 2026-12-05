# Architecture decision

- Architecture: **frontend_only**
- State: **decided**
- Rule: R7_READ_ONLY_PRODUCT
- Confidence: 0.8
- Executable: yes
- Generation route: `static_reconstruction`

## Rationale

no storage requirement was observed and none was approved, so the reconstruction is frontend-only

## Required capabilities

None.

## Backend scope

- No backend scope.

## Assumptions

None approved.

## Reversal conditions

- an evidence-backed write affordance is observed on re-inspection
- the plan is re-inspected and the cited evidence no longer exists
