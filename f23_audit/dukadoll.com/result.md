# Reconstruction result: blocked

- Code: `blocked.needs_user_input`
- Exit code: 2
- Architecture: frontend_only
- Decision state: needs_user_input
- Route: `none`
- Reconstruction: `rec-babaab59c77e`
- Published project: `none`

## Message

the reference needs an operational workflow the inspection never exercised (cap.order_creation, cap.persistent_cart); an explicit product assumption is required before anything is built

## Checks exercised

None. Nothing was built or verified.

## Details

```json
{
  "blocking_reason": "the reference needs an operational workflow the inspection never exercised (cap.order_creation, cap.persistent_cart); an explicit product assumption is required before anything is built",
  "unresolved_requirements": [
    "cap.order_creation",
    "cap.persistent_cart"
  ],
  "generation_conditions": [
    "an explicitly approved product assumption must permit the operational workflow, bound to this reference"
  ]
}
```
