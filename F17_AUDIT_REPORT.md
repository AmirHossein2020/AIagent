# F17 — Frontend Quality & Reliability Audit

**Verdict: NOT READY** for general multi-resource application generation.
**Scope:** generated React frontends (deterministic scaffold + one fresh real-LLM application)
against their real Django backends. **No production source file was modified and nothing was
committed.** All new artifacts live under [`f17_audit/`](f17_audit).

---

## 1. Method and evidence base

| Item | Detail |
| --- | --- |
| Domains generated deterministically | restaurant, inventory (new F17 plan), appointment, expense, library — all `READY` (`f17_audit/logs/det_*.log`) |
| Real-LLM domain | restaurant, real planner + architect + LLM `App.jsx`, `READY`, 69 runtime checks, no scaffold fallback (`f17_audit/logs/llm_restaurant.log`) |
| Browser | Chromium via the preview tools, real Vite dev server + real Django, no mocks |
| Static inventory | [`f17_audit/field_controls.md`](f17_audit/field_controls.md) (`analyze_controls.py`, read-only) |
| Test matrix | [`f17_audit/test_matrix.md`](f17_audit/test_matrix.md) — 48 reproducible cases (A1–A19, B1–B9, C1–C9, D1–D11) with per-domain results |
| Evidence | logs in `f17_audit/logs/`; screenshots [`restaurant_menu_item_fk_error.png`](f17_audit/evidence/restaurant_menu_item_fk_error.png), [`appointment_datetime_utc_shift.png`](f17_audit/evidence/appointment_datetime_utc_shift.png); DOM/API captures in [`f17_audit/evidence/browser_captures.md`](f17_audit/evidence/browser_captures.md) |
| Slow/normal API | `f17_audit/slow_proxy.py` (4 s delay) used only for the loading-state case; no app code changed |
| Not counted as proof | runtime/API integration checks and the Node harness are treated as supporting evidence only; every PASS below has a browser observation |

Because the resource forms, list and item components are generated deterministically for **all**
domains (including the real-LLM run, where only `App.jsx` is LLM-authored), a control defect found
in one domain is a generator defect, not a domain defect. The domain table in §7 shows where each
one was reproduced.

---

## 2. Critical and high-severity findings

### D1 — CRITICAL — Local datetimes are stored as UTC, silently shifting bookings

* **Where** generated `*Form.jsx` (`datetime-local` → raw `YYYY-MM-DDThh:mm`), generated
  `settings.py` (`TIME_ZONE = "UTC"`, `USE_TZ = True`).
* **Observed** appointment (browser TZ `Asia/Tehran`, UTC+03:30): user types `09:00`, API stores
  `2026-11-16T09:00:00Z`, and reading it back in the same zone gives **12:30** — a 3.5 h shift.
  Same behaviour in restaurant `placed_at`, inventory `timestamp`, library `borrowed_at/due_at`.
* **Impact** every booking/scheduling domain books the wrong time; no timezone indicator is shown
  in the UI, and the inline editor exposes the raw `…Z` string.
* **Repro** appointment domain → *Appointments* → fill starts/ends with `2026-11-16T09:00` /
  `09:30` → Add → `GET /api/appointments/` shows `starts_at: "2026-11-16T09:00:00Z"`;
  `new Date(starts_at).toLocaleString('en-GB', {timeZone:'Asia/Tehran'})` → `16/11/2026, 12:30:00`.
  Capture: [`f17_audit/evidence/browser_captures.md`](f17_audit/evidence/browser_captures.md) §E1,
  [`appointment_datetime_utc_shift.png`](f17_audit/evidence/appointment_datetime_utc_shift.png).

### D2 — CRITICAL — Relationships are raw numeric database ids, not selectors

* **Where** `DomainTemplateGeneratorAgent._form_source` / `_item_source` (FK branch) —
  `<input type="number" placeholder="ID of an existing <resource>">`; label
  “Category (Category id)”.
* **Observed** in all five deterministic domains and the real-LLM app (screenshot):
  restaurant MenuItem “Category (Category id)” accepts `999` → `category: Invalid pk "999" -
  object does not exist.`; inventory StockMovement needs product/supplier ids; library Loan needs
  book/member ids; appointment needs customer/service/staff ids.
* **Impact** the user must know internal primary keys; not a usable relationship UI (explicitly
  out of scope per this audit), and typos produce raw backend errors.
* **Repro** restaurant → *Menu_items* → set Name/Price, Category `999`, Add.

### D3 — HIGH — Many-to-many is comma-separated ids, empty sends `[0]`, and cannot be edited

* **Where** `_form_source` m2m branch (`input type="text"`, “Author ids, comma separated”);
  `_item_source` skips m2m (`if field.relation == "m2m": continue`).
* **Observed** library Book: `1,2` works (`authors: [2,1]`), but leaving it empty sends
  `authors: [0]` → `authors: Invalid pk "0" - object does not exist.`; the inline editor has no
  authors control at all, so a book's authors can never be changed.
* **Repro** library → *Books* → Title “Only title”, leave Authors empty → Add → error above;
  Edit an existing book → labels are only Title/Isbn/Published year.

### D4 — HIGH — Optional date/datetime/m2m fields cannot be left empty; optional int silently 0

* **Where** `*Form.jsx` payload mapping sends the raw state (`""` for empty date/datetime,
  `[0]` for empty m2m, `0` for an untouched optional int).
* **Observed** library Member `joined_on` empty → `joined_on: Date has wrong format. Use
  YYYY-MM-DD.`; Loan `returned_at` empty → `Datetime has wrong format…`; Book
  `published_year` empty → stored `0`; Book authors empty → `[0]` (D3).
* **Impact** optional model fields are effectively required or silently falsified. Backend,
  contract and adapter all allow `null` — only the generated UI does not send it.
* **Repro** library → *Members* → Name “Grace”, leave Joined on empty → Add.

### D5 — HIGH — Repeated clicks create duplicate records

* **Where** form submit button (`disabled={saving}`, `setSaving(true)` inside `handleSubmit`).
* **Observed** three synchronous clicks on Add created **three** identical categories
  (`Dup`, `Dup`, `Dup`); two clicks in the real-LLM app created **two** identical menu items.
* **Impact** accidental double-clicks and slow networks duplicate financial/inventory data.
* **Repro** restaurant → *Categories* → fill “Dup” → `button.click(); button.click(); button.click()`
  (or double-click the button) → `GET /api/categories/` shows three records.

### D6 — HIGH — FK and M2M state survives a successful create

* **Where** `*Form.jsx` reset block only clears non-FK/M2M fields.
* **Observed** inventory: first stock movement with product 1, then a second submit without
  touching the product field still sent `product: 1`; library: a second book inherited
  `authors: [2,1]` from the previously saved book while the Authors input looked untouched.
* **Impact** records are silently linked to the previous record's relations — a data-integrity
  bug that is invisible in the UI.
* **Repro** inventory → *Stock_movements* → create with product 1, then create again with only
  quantity/timestamp → both movements have product 1.

---

## 3. Medium findings

| ID | Finding | Evidence / repro |
| --- | --- | --- |
| D7 | `choices` is a `<select>` in the add form but a free-text `<input>` in the inline editor; invalid input surfaces a raw API error | restaurant Order edit → `bogus` → `status: "bogus" is not a valid choice.` (appointment/library same) |
| D8 | Errors are not associated with fields: no `aria-invalid`, no `aria-describedby`, no per-field text; the same text is rendered twice (form + global alert); messages are raw DRF text | restaurant menu item `999`, inventory stock movement, library member |
| D9 | No loading state: `useResources` exposes `loading` but the shell never renders it, so a slow API shows the false empty state (“No records yet…”) for the whole wait | slow proxy (4 s): immediate snapshot `emptyState: true, itemCount: 0, loadingText: false`; after 6 s `itemCount: 6` |
| D10 | UI ordering differs from the backend after a create (append) and silently reorders after reload (newest-first) | restaurant categories: UI `Mains, Zeta, Alpha` vs API `Alpha, Zeta, Mains`; identical after reload |
| D11 | No pagination/virtualisation: 301 products render as one list, 38 434 px tall | inventory, `Product.objects.bulk_create` 300 rows |
| D12 | Optional numeric fields have no “empty” representation (untouched optional int = `0`) | library Book `published_year: 0` |

## 4. Low findings

| ID | Finding |
| --- | --- |
| D13 | Numeric inputs omit `step`; the spinner moves by 1 for decimal fields (typing decimals works in Chromium) |
| D14 | Tab labels are snake_case: `Menu_items`, `Order_items`, `Staff_members`, `Stock_movements` |
| D15 | Long `text` fields are a textarea in the add form but a single-line input in the inline editor; datetime/choice controls also differ between add and edit |
| D16 | Real-LLM run: document title “Restaurant Order Management API” vs page heading “Restaurant Order Management” |

---

## 5. What works (verified)

* **CRUD wiring (F16) holds**: create/update/delete update the UI immediately from the server
  response, no reload needed; verified on restaurant, expense, library, appointment, inventory and
  the real-LLM app (menu item price 12.50 → 13.75, order status `served`, row removal).
* **No false success**: failed requests keep the record, keep the editor open and show the error;
  backend-down test produced `Request failed with status 500` with the row preserved.
* **Decimal precision** is preserved end-to-end (`4.50`, `12.50`, `13.75` → `"4.50"`, `"12.50"`,
  `"13.75"`), **required `date`** fields round-trip correctly (`2026-11-10`), **optional `fk`**
  maps to `null` (inventory `supplier`), **booleans** use checkboxes, datetime *add* controls are
  `datetime-local`.
* **No browser console errors** (React or unhandled rejections) in any session; the only console
  entries were Vite debug lines and the deliberate 4xx/5xx network responses.
* **Empty collections** show a clear empty state; **tab switching** preserves loaded state;
  refresh shows the persisted data.

---

## 6. Prioritized defect list

| Priority | ID | Severity | Summary |
| --- | --- | --- | --- |
| 1 | D1 | Critical | Local datetime stored as UTC → appointments/orders shifted |
| 2 | D2 | Critical | FK fields are raw id inputs, no selector from the related API |
| 3 | D3 | High | M2M is comma-separated ids, empty → `[0]`, not editable after creation |
| 4 | D4 | High | Optional date/datetime/m2m cannot be empty; optional int becomes 0 |
| 5 | D5 | High | Repeated clicks create duplicate records |
| 6 | D6 | High | FK/M2M state persists into the next create |
| 7 | D7 | Medium | Choice fields are free text in the inline editor |
| 8 | D8 | Medium | Errors not field-associated, duplicated, raw backend text |
| 9 | D9 | Medium | No loading state; false empty state during slow requests |
| 10 | D10 | Medium | Ordering differs from the backend until reload |
| 11 | D11 | Medium | No pagination/virtualisation for large collections |
| 12 | D12 | Medium | Optional numeric has no empty value |
| 13 | D13 | Low | Missing `step` on numeric inputs |
| 14 | D14 | Low | Snake_case tab labels |
| 15 | D15 | Low | Add vs edit control inconsistency for text/datetime/choice |
| 16 | D16 | Low | Title vs heading mismatch in the LLM run |

---

## 7. Domain results

| Domain | Source | READY | Main defects reproduced |
| --- | --- | --- | --- |
| Restaurant ordering | deterministic | yes | D1, D2, D5, D7, D8, D10, D14 |
| Inventory management | deterministic (F17 plan) | yes | D1, D2, D4 (sticky FK), D5, D8, D11 |
| Appointment booking | deterministic | yes | D1 (worst impact), D2, D8 |
| Expense management | deterministic | yes | D2, D8 (required date + decimal OK) |
| Library management | deterministic | yes | D3, D4, D2, D8 |
| Restaurant ordering | **fresh real-LLM** | yes | D2, D5, D7/D15 (deterministic forms), D16 |

The real-LLM frontend is not a fallback: its `App.jsx` imports `useResources`, passes
`(record, changes)`/`(record)` and validation passed without restoring the scaffold.

---

## 8. Recommended minimal remediation plan (no code written in this phase)

1. **Relation selectors (D2, D3).** Generate, per FK/M2M field, a component that loads the
   related resource through the existing `useResources`-style loader and renders `<select>`
   (single) / `<select multiple>` or checkbox list (m2m), with a placeholder for “none”. Keep the
   value as the related record's id in the payload. Include the m2m control in the inline editor.
2. **Empty-value mapping (D4, D12).** One shared `toPayload(field, value)` helper: empty
   date/datetime/number/m2m → `null`/`[]`, booleans untouched. Use it in every generated form and
   editor. This also removes the `[0]` m2m bug.
3. **Datetime handling (D1).** Send `new Date(localValue).toISOString()` from `datetime-local`
   inputs, render the edit value back in local time (`toLocalInputValue`), and state the zone in
   the label. Keep `settings.TIME_ZONE` unchanged.
4. **Submit idempotence (D5).** Guard with a ref (`submitting.current`) set synchronously, not
   only `useState`, and/or issue the create through the controller with an in-flight lock.
5. **Reset relations (D6).** After a successful create, reset FK/M2M state to the same “empty”
   representation used by the payload helper.
6. **Inline editor parity (D7, D15).** Reuse the add-form control renderer in the item editor so a
   field has one control everywhere (select/date/datetime-local/number/textarea/checkbox).
7. **Field-scoped errors (D8).** Return `{field, message}` from the controller, mark the matching
   input `aria-invalid`, render the message next to it, and stop duplicating it in the global alert
   (global alert only for non-field errors).
8. **Loading and ordering (D9, D10).** Render the controller's `loading` flag (skeleton or
   “Loading…”), and sort the list with the same ordering the API uses (or insert created records
   at the position the API returns on reload).
9. **Large lists (D11).** Add simple client-side pagination (e.g. 50 rows) in the generated list.
10. **Cosmetics (D13, D14, D16).** `step="any"` for decimals, `step="1"` for ints; humanise tab
    labels (`Menu items`); align title/heading with the project name.

Items 1–6 are required before this generator can be called READY; 7–9 are required for a
production-quality frontend; 10 is polish.

---

## 9. Limits of this audit

* One browser, one timezone (`Asia/Tehran`) and Chromium only; no Safari/Firefox or mobile layout
  review, and no automated accessibility scan (manual DOM checks only).
* Large-collection testing used 301 rows; degradation beyond that is projected, not measured.
* Only one fresh real-LLM application was generated in this phase (restaurant); the deterministic
  domains are the same generator code, but LLM-specific layout variance is under-sampled.
* No performance profiling of React renders was done; only wall-clock/DOM observations.
