# F17 browser evidence — captured DOM/API snippets

Re-captured on 2026-11-13 after the audit run, against the same generated artifacts under
`f17_audit/outputs/` (no production code changed, nothing re-generated). Chromium via the
preview tools, real Vite dev server, real Django backend, browser timezone `Asia/Tehran` (UTC+03:30).

---

## E1 — D1: local datetime stored as UTC (appointment booking)

Backend `:8042`, frontend `:5243`.

1. Open *Appointments*, fill the three relationship inputs with `1`, and set
   *Starts at* = `2026-11-17T09:00`, *Ends at* = `2026-11-17T09:30` in the
   `<input type="datetime-local">` controls.
2. Click **Add**.
3. `GET /api/appointments/`:

```
id=2 starts_at=2026-11-17T09:00:00Z ends_at=2026-11-17T09:30:00Z
id=1 starts_at=2026-11-16T09:00:00Z ends_at=2026-11-16T09:30:00Z
```

4. The list item renders the stored value verbatim:

```
scheduled | Customer: 1 | Service: 1 | Staff member: 1 |
Starts at: 2026-11-16T09:00:00Z | Ends at: 2026-11-16T09:30:00Z | ...
```

5. Interpreting that instant in the browser's zone:
   `new Date('2026-11-16T09:00:00Z').toLocaleString('en-GB', {timeZone:'Asia/Tehran'})`
   → `16/11/2026, 12:30:00`.

So a booking the user made for **09:00 wall-clock** is the instant **12:30 local**, and the UI
gives no zone hint. Screenshot: `f17_audit/evidence/appointment_datetime_utc_shift.png`.

Related control defects visible in the same capture: the three relationship inputs are
`<input type="number" placeholder="ID of an existing customer|service|staff_member">` (D2), the
datetime inline editor for the same resource is `<input type="text">` prefilled with
`2026-11-16T09:00:00Z` (D15/A5), and the tab label is `Staff_members` (D14).

---

## E2 — D3: empty many-to-many sends `[0]`; m2m missing from the inline editor (library)

Backend `:8044`, frontend `:5245`, *Books*.

1. Add-form controls: `Title` (text), `Isbn` (text), `Published year` (number),
   `Authors (Author ids, comma separated)` (`<input type="text">`).
2. Set *Title* = `No authors evidence`, leave *Authors* empty, click **Add**.
3. `[role="alert"]` text:

```
authors: Invalid pk "0" - object does not exist.
```

   The record is not created (correct: no false success), but the request that was sent
   contained `authors: [0]`, so an optional relationship cannot be left empty.

4. Existing record `Earthsea` (`authors: [2,1]`), click **Edit** — the editor contains:

```
labels:   Title, Isbn, Published year
controls: text("Earthsea"), text("1,2"), number("0")
```

   There is no authors control, so a book's authors can never be changed after creation.

Screenshot capture for this case was blocked by the preview window not being drawn
(`Could not capture the preview page: it has not been drawn yet`); the DOM/alert text above was
captured live and is reproducible with the steps listed.

---

## E3 — already captured during the audit run

* `f17_audit/evidence/restaurant_menu_item_fk_error.png` — restaurant *Menu_items*, FK
  `Category (Category id)` number input with `999`, error rendered **twice** (form + global
  alert), snake_case tab labels.
* Restaurant duplicate create (D5), ordering (D10), slow-proxy loading state (D9), inventory
  301-row list (D11) and the real-LLM double-submit were captured as DOM/API readings in
  [`../test_matrix.md`](../test_matrix.md); those sessions' servers are stopped.
