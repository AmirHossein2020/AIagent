# F17 test matrix — generated multi-resource frontends

Everything below was executed in this audit. Frontends were generated into
`f17_audit/outputs/<domain>/`, served by Vite with a real Django backend, and driven in
Chromium through the preview tools. No production source file was modified; no `create()`
shim or other workaround was installed. DOM/API captures for the browser-only rows are in
[`evidence/browser_captures.md`](evidence/browser_captures.md).

## How to reproduce

```bash
# 1. generate the deterministic domains (planner/architect fixtures only; production pipeline otherwise)
for d in restaurant inventory appointment expense library; do
  mkdir -p f17_audit/outputs/$d
  (cd f17_audit/outputs/$d && ../../../venv/Scripts/python.exe ../../../f17_audit/run_domain.py $d) \
    > f17_audit/logs/det_$d.log 2>&1
done

# 2. static control inventory (form vs inline editor)
venv/Scripts/python.exe f17_audit/analyze_controls.py     # -> f17_audit/field_controls.md

# 3. fresh real-LLM application (real planner + architect + App.jsx)
mkdir -p f17_audit/outputs/llm_restaurant
(cd f17_audit/outputs/llm_restaurant && ../../../venv/Scripts/python.exe ../../../remediation/run_llm.py restaurant) \
  > f17_audit/logs/llm_restaurant.log 2>&1

# 4. serve one domain (example: restaurant)
cd "f17_audit/outputs/restaurant/output/F17 Restaurant Ordering/backend"
../../../../../venv/Scripts/python.exe manage.py migrate
../../../../../venv/Scripts/python.exe manage.py runserver 8040 --noreload
cd ../frontend
VITE_API_PROXY_TARGET=http://127.0.0.1:8040 npm run dev -- --port 5240 --strictPort --host 127.0.0.1
# open http://127.0.0.1:5240/ and run the probes listed per row

# 5. slow-API / loading state (restaurant)
F17_TARGET=http://127.0.0.1:8040 venv/Scripts/python.exe f17_audit/slow_proxy.py 4 8031
# then a second Vite on :5241 with VITE_API_PROXY_TARGET=http://127.0.0.1:8031
```

Ports used: restaurant `8040/5240` (+ slow `8031/5241`), inventory `8041/5242`,
appointment `8042/5243`, expense `8043/5244`, library `8044/5245`, real-LLM `8045/5246`.

## A. Field-specific controls (static inventory + browser confirmation)

`f17_audit/field_controls.md` holds every field/control pair; browser confirmation was done by
reading the rendered `<label>`/control pairs on each domain's forms.

| # | Case | restaurant | inventory | appointment | expense | library | real-LLM |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | `choices` add form is a `<select>` with only valid options | PASS (`open/preparing/served/paid`) | n/a | PASS (`scheduled/completed/cancelled`) | n/a | n/a | PASS (`pending/…/cancelled`) |
| A2 | `choices` inline edit is a `<select>` | **FAIL** — `<input type="text">` | n/a | **FAIL** — text input | n/a | n/a | **FAIL** (same component) |
| A3 | `date` add/edit control is `type="date"` and payload `YYYY-MM-DD` | n/a | n/a | n/a | PASS (`spent_on` `2026-11-10`) | PASS (`joined_on`) | n/a |
| A4 | `datetime` add control is `datetime-local` | PASS | PASS | PASS | n/a | PASS | PASS |
| A5 | `datetime` inline edit keeps the same control and sends the same format | **FAIL** — text input prefilled `2026-11-14T09:00:00Z` | **FAIL** | **FAIL** (×2) | n/a | **FAIL** (×3) | **FAIL** |
| A6 | local datetime input keeps the user's wall-clock time | **FAIL** — 09:00 → stored `09:00Z` (12:30 in Asia/Tehran) | FAIL (same) | **FAIL** — 09:00 → `09:00Z`; the item renders the raw `…Z` string (= 12:30 local) | n/a | FAIL | FAIL |
| A7 | `int` add/edit control is numeric | PASS | PASS | PASS | n/a | PASS | PASS |
| A8 | `decimal` control keeps precision | PASS (`4.50`, `12.50`, `13.75`) | PASS (`3.50`) | PASS (`40.00`) | PASS (`12.50` → `"12.50"`) | n/a | PASS (`4.50`) |
| A9 | numeric control declares a sensible `step` | **FAIL** — no `step` (spinner moves by 1) | FAIL | FAIL | FAIL | FAIL | FAIL |
| A10 | `bool` add/edit control is a checkbox | PASS (`available`) | n/a | n/a | n/a | n/a | PASS |
| A11 | optional `date`/`datetime` can be left empty | n/a | n/a | n/a | n/a | **FAIL** — `joined_on` → 400 `Date has wrong format`; `returned_at` → 400 `Datetime has wrong format` | n/a |
| A12 | optional `int` keeps "unknown" as empty | n/a | n/a | n/a | n/a | **FAIL** — `published_year` silently stored as `0` | n/a |
| A13 | optional `fk` can be left empty | n/a | PASS — `supplier: null` | n/a | n/a | n/a | n/a |
| A14 | `fk` uses a selector populated from the related API | **FAIL** — number input, placeholder “ID of an existing category” | **FAIL** ×2 | **FAIL** ×3 | **FAIL** ×2 | **FAIL** ×2 | **FAIL** |
| A15 | `fk` inline edit uses a selector | **FAIL** — number input | **FAIL** | **FAIL** | **FAIL** | **FAIL** | **FAIL** |
| A16 | `m2m` supports selecting several related records | **FAIL** — `input type=text`, label “Author ids, comma separated” | n/a | n/a | n/a | **FAIL** | n/a |
| A17 | `m2m` can be edited after creation | n/a | n/a | n/a | n/a | **FAIL** — field absent from the inline editor | n/a |
| A18 | `m2m` left empty is sent as `[]` | n/a | n/a | n/a | n/a | **FAIL** — `authors: Invalid pk "0" - object does not exist.` | n/a |
| A19 | long `text` control is a textarea in add and edit | n/a | n/a | add PASS / edit **FAIL** (`input type=text`) | add PASS / edit **FAIL** | add PASS / edit **FAIL** | add PASS |

## B. Validation and error handling

| # | Case | Result | Evidence |
| --- | --- | --- | --- |
| B1 | required `date` missing | PASS (client: “A timestamp is required.” only for datetime; `date` is required by API) | inventory |
| B2 | required `datetime` missing | PASS (client message) but not attached to the field | inventory `stock_movement` |
| B3 | required `fk` missing | **FAIL** — no client validation; request sent; raw `product: This field may not be null.` shown twice | inventory, restaurant `order.customer` |
| B4 | invalid `choices` value in the inline editor | error surfaced, row preserved, editor stays open (no false success) but message is raw API text | restaurant `status: "bogus" is not a valid choice.` |
| B5 | non-existent related id | raw `category: Invalid pk "999" - object does not exist.` shown twice, no field association | restaurant menu item |
| B6 | empty optional `date`/`datetime`/`m2m` | **FAIL** — see A11/A18 | library |
| B7 | error is attached to the offending field (`aria-invalid`, inline message) | **FAIL** — no `aria-invalid`/`aria-describedby`, no per-field text | all domains |
| B8 | error appears once | **FAIL** — identical text in the form and in the global alert | all domains |
| B9 | network failure (backend stopped) | PASS — row preserved, error shown, no false success | restaurant, real-LLM |

## C. CRUD consistency

| # | Case | Result | Evidence |
| --- | --- | --- | --- |
| C1 | create persists and appears immediately | PASS | restaurant (categories, menu items, orders), inventory, appointment, expense, library, real-LLM |
| C2 | update persists and the row updates without reload | PASS | restaurant order `served`, menu item price, real-LLM menu item 13.75, library/member |
| C3 | delete persists and the row disappears without reload | PASS | restaurant order, real-LLM menu item |
| C4 | no false success on failure | PASS | B4, B9 |
| C5 | no duplicate rows after refresh | **FAIL** — tripled Add created 3 identical categories; double Add in the real-LLM app created 2 identical menu items | restaurant, real-LLM |
| C6 | surviving data after refresh | PASS | restaurant categories/menu items, inventory stock movements |
| C7 | ordering matches the backend | **FAIL** — after create the UI appends (`Mains, Zeta, Alpha`) while the API returns newest-first (`Alpha, Zeta, Mains`); the UI reorders on reload | restaurant |
| C8 | string vs numeric ids | PASS (controller normalises; API uses numeric ids) | unit-level `recordIdentity` tests + browser |
| C9 | form state is reset after a successful create | **FAIL** — `fk` and `m2m` state is not cleared, so the next record silently reuses the previous relation | inventory (`product` stayed 1), library (second book inherited authors `[2,1]`) |

## D. UI reliability

| # | Case | Result | Evidence |
| --- | --- | --- | --- |
| D1 | empty collections | PASS — “No records yet. Add the first one above.” | all domains |
| D2 | large collection | **FAIL (degraded)** — 301 products render as one DOM list, 38 434 px tall, no pagination/virtualisation | inventory |
| D3 | slow API responses | **FAIL** — with a 4 s delay the pages show the false empty state for the whole wait, with no loading indicator | restaurant via `f17_audit/slow_proxy.py` |
| D4 | repeated clicks | **FAIL** — duplicates (C5) | restaurant, real-LLM |
| D5 | loading state | **FAIL** — `useResources` exposes `loading`, the shell never renders it | restaurant (slow proxy) |
| D6 | error recovery | PASS — after a failed save the form keeps the input and the editor stays open | restaurant, library |
| D7 | switching resource tabs | PASS in the tabbed shell (state survives); the real-LLM app renders all sections at once | restaurant, real-LLM |
| D8 | forms with many fields | PASS structurally (max 7 controls, appointment) | appointment |
| D9 | browser console errors | PASS — no React errors or unhandled rejections in any session; only Vite debug + the deliberate 4xx/5xx network responses | all sessions |
| D10 | tab labels are human-readable | **FAIL** — `Menu_items`, `Order_items`, `Staff_members`, `Stock_movements` | restaurant, appointment, inventory |
| D11 | project title matches the page heading | **FAIL (LLM run)** — document title “Restaurant Order Management API”, heading “Restaurant Order Management” | real-LLM |

## E. Domain coverage

| Domain | Generation | Result summary |
| --- | --- | --- |
| Restaurant ordering (deterministic) | READY, 69 runtime checks | choices add-select OK / edit text, FK raw ids, datetime UTC shift, duplicates, ordering |
| Inventory management (deterministic, F17 plan) | READY | optional FK null OK, required FK unvalidated client-side, datetime UTC shift, 301-row list |
| Appointment booking (deterministic) | READY | datetime shift reproduced on the booking fields, FK raw ids, notes textarea only in add |
| Expense management (deterministic) | READY | required date OK, decimal precision OK, FK raw ids |
| Library management (deterministic) | READY | m2m comma ids, m2m empty → `[0]`, m2m not editable, optional date/datetime rejected |
| Restaurant ordering (fresh real-LLM) | READY, 69 runtime checks | same control defects (deterministic components), duplicates on double-click, controller-based CRUD works |

Deterministic and real-LLM results are kept separate above; the real-LLM run's `App.jsx` was
LLM-authored and passed validation without falling back to the deterministic shell
(`f17_audit/logs/llm_restaurant.log`).
