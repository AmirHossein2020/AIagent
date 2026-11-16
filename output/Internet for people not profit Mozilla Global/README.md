# Internet for people not profit Mozilla Global

Reconstruction of https://www.mozilla.org/ generated from a validated website specification.

- plan id: `wplan-2d2de1e1a0a9`
- reconstruction id: `rec-bb152785d5b3`
- project type: `frontend_only`
- pages: 4 · database resources: 0

## Routes

- `/en-US/` → `page-en-us`
- `/en-US/privacy/websites/cookie-settings/` → `page-en-us-privacy-websites-cookie-settings`
- `/en-US/products/` → `page-en-us-products`
- `/` → `page-root`

## Run

```
cd frontend
npm install
npm run dev
```

Routes are hash routes: `/#/guides/` renders the page declared at `/guides/`.

## What this application does not do

- form submission: no form was submitted during inspection, so validation, error surfaces and any server-side effect are unknown
- control activation: clicks, toggles, menus and tabs were counted, never exercised
- client-side state: tabs, modals, accordions and client routing were not measured
- authentication: access-controlled areas were not inspected
- data mutation: no create, update or delete was performed, so write behaviour is unknown
- body copy was not captured by the inspection, so sections show the measured
  structure (role, heading, text length, link count) rather than invented prose;
- images are alt-text placeholders that record the observed URL (the app never
  requests the source site at runtime);
- forms render the observed controls and state that submission is unknown.
