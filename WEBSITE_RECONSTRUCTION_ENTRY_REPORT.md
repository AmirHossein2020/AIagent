# dukadoll.com: URL routing and storefront UI/UX repair

## 1. Root cause of the URL-routing problem

`main.py` passed every prompt straight to `Orchestrator.build_project`, and that method
always called `ManagerAgent.plan_project` followed by the Architect. There was no URL
detection before planning. A domain such as `dukadoll.com` was therefore read as a project
description: the Planner inferred a resource from the domain and produced a generic
application contract. The Phase 1–7 website pipeline existed, but only behind its own CLI
(`python -m website_plan`, `python -m website_inspired`); the user-facing entry point never
selected it.

A second, independent defect surfaced during inspection: dukadoll was classified as
**documentation** (confidence 0.67) because any two generic section-navigation blocks were
treated as documentation affordances. That would have produced a docs site for a storefront
even after routing was fixed.

## 2. Files and functions modified

- `core/website_request.py` (new): `WebsiteRequest`, `normalize_url`, `parse_website_request`.
- `core/orchestrator.py`: `build_website`, plus the URL branch at the top of `build_project`.
- `website_inspired/brief.py`: structural ecommerce signals (product route families,
  builder routes, collection sections); removed generic section-navigation as a docs signal;
  `SECTION_KINDS` gained `product` and `collections`; `_new_navigation` excludes detail pages.
- `website_inspired/content.py`: commerce theme detection; doll-atelier brand/product/
  collection content; product-detail pages; collection pages; category-specific FAQ, quotes
  and contact subjects; `ecommerce_pages(..., reference)` dispatch.
- `website_inspired/frontend.py`: `BagContext`, `ProductDetail`, `Collections`, shared bag in
  the header and catalogue, product links, illustrated `Cover` motifs, hero lookbook,
  storefront CSS and responsive rules; `SITE.commerce`.
- `website_inspired/verify.py`: product-detail and shared-bag checks; stable mobile screenshot
  (closed menu, cleared bag); the new checks count towards the report.
- `website_inspired/generate.py`: writes the validated `WebsiteSpec` artifacts when a URL is
  inspected.
- `test_website_request.py` (new): normalization and routing tests.
- `test_website_inspired.py`: dukadoll classification/storefront regression test.
- `WEBSITE_RECONSTRUCTION_ENTRY_REPORT.md` (this report).

## 3. Domain-only detection and normalization

`parse_website_request` accepts exactly two shapes:

- the entire prompt is a URL or bare domain (`dukadoll.com`, `www.dukadoll.com`,
  `https://dukadoll.com`, `http://dukadoll.com`, `https://www.dukadoll.com`);
- a URL/domain followed by `,`, `;` or a newline and additional instructions.

`normalize_url` adds `https://` when no scheme is present, lowercases the host, drops default
ports and fragments, and keeps the path/query. A domain mentioned inside prose
(`build a shop like dukadoll.com`) does **not** match and stays on the generic pipeline.
`localhost` and numeric IPs do not match the public-domain pattern.

## 4. How reconstruction is selected

`Orchestrator.build_project` calls `parse_website_request` before constructing any plan. When
it returns a request, `build_website` runs:

```
inspection -> WebsiteSpec (validated) -> WebsitePlan (validated) -> brief
-> website-specific React frontend -> Vite build -> Playwright verification
```

The Planner and Architect are never called on this path. The generic application pipeline
and its `api_only`, `frontend_only` and `full_stack` behaviour are unchanged. If inspection,
specification, planning, generation, installation, build or verification fails, the method
prints the real error and returns failure; it never falls back to CRUD generation and never
claims success.

## 5. Category drives the interface

Structural classification for dukadoll now yields **ecommerce** (confidence 0.74):

```
ecommerce 7 · documentation 0 · marketing 2 · editorial 0
signals: individual products are nested under a catalogue prefix (2 routes),
         a builder route lets visitors assemble a product (/customize),
         product routes (/products/dolls, /products/doll-clothes)
```

The content layer additionally reads the reference's own routes/headings (doll, clothes,
box, keepsake, builder; including Persian words) and selects a doll-atelier theme rather than
the generic bookshop pool. The result is 16 pages:

- `/` — storefront home with hero lookbook, collection tiles, new arrivals, process, quotes,
  atelier story and gift CTA;
- `/catalogue/` — searchable, filterable, sortable 9-product catalogue with a shared bag;
- `/collections/dolls/`, `/collections/wardrobe/`, `/collections/keepsake-boxes/`;
- nine `/catalogue/<product>/` detail pages with large original art, price, maker,
  description, care details, quantity, add-to-bag and related products;
- `/about/`, `/contact/`.

Navigation stays flat (Home, Shop, Atelier, Contact); product and collection pages are reached
from listings, not stuffed into the header.

## 6. Visual improvements

- Hero now shows a three-card product lookbook instead of a monogram tile.
- Product art is generated, original and motif-specific (doll, dress, box, star, book) with
  distinct palettes and stitched borders; no photography and no remote assets.
- Collection cards have distinct hues and art per collection instead of identical tiles.
- Product detail has a gallery-scale illustration, breadcrumb, typographic hierarchy, price,
  maker, details, quantity stepper and related grid.
- A single in-memory bag is shared between catalogue, product detail and header.
- The mobile screenshot captures the site as a first-time visitor sees it: menu closed, bag
  empty, no leftover state.

## 7. Test results

| Check | Result |
|---|---|
| `test_website_request.py` + `test_website_inspired.py` | **31 tests, OK** |
| Regression suite (`test_website_generation`, `test_website_plan`, `test_domain`, `test_f20_shell`, `test_site_spec`, `test_site_inspection`, `test_scaffold`) | **361 tests, OK (1 skipped)** |
| Dukadoll production build | passed (Vite, ~1.0 s) |
| Dukadoll browser verification | **59 passed, 3 skipped** |
| Phase 7 editorial/docs shared-frontend builds | both passed |

The 3 skipped browser checks are category-gated (no documentation sidebar, no editorial
archive, no catalogue on the docs site), not failures. One earlier regression run hit the
legacy 1-second crawl-deadline test under heavy disk pressure; a clean rerun passed all 361.

## 8. Actual end-to-end result for `dukadoll.com`

Command run with no arguments other than the domain:

```
python main.py dukadoll.com
```

The log records:

1. `Website reconstruction request detected.`
2. `Reference URL: https://dukadoll.com/`
3. `Website inspection started: https://dukadoll.com/`
4. `WebsiteSpec generated and validated.`
5. `WebsitePlan generated and validated: 8 page(s)`
6. `Website category: ecommerce (storefront, confidence 0.74)`
7. `New brand: Pip & Posy — A doll, a wardrobe, a little world.` (interactive run)
8. `Website brief: 16 page(s), 4 nav item(s)`
9. `Website-specific frontend generated` and `Website build passed`
10. `Browser verification: PASSED (59 passed, 3 skipped)`

Artifacts: `f23_audit/dukadoll.com/` contains `inspection/`, `spec/`, `website_plan.json`,
`website_brief.json`, `verification.json`, `verification.md`, `end_to_end.log`,
`interactive_input.log` and screenshots.
The generated application is `output/Pip and Posy`.

The Planner never ran and no CRUD resources were created.

## 9. Screenshots

All captured by the verification run at 1440×900 and 390×844:

- `f23_audit/dukadoll.com/screenshots/home-desktop.png`
- `f23_audit/dukadoll.com/screenshots/home-mobile.png`
- `f23_audit/dukadoll.com/screenshots/home-tablet.png`
- `f23_audit/dukadoll.com/screenshots/catalogue-desktop.png`
- `f23_audit/dukadoll.com/screenshots/product-mila-in-the-meadow-desktop.png`
- `f23_audit/dukadoll.com/screenshots/collection-dolls-desktop.png`
- plus one desktop screenshot per route (about, contact, all nine products, all collections).

I reviewed the desktop home, catalogue, collection, product detail and mobile screenshots;
that review drove the fixes above (hero lookbook, varied collection art, doll-specific copy,
closed mobile menu, empty initial bag).

## 10. Remaining limitations

- The generated site is an independent English-language boutique inspired by the reference's
  structure and flow; it does not reproduce dukadoll's Persian copy, brand, products or
  imagery, and it is not a pixel clone.
- The bag is deliberately in-memory: no checkout, payment or order is claimed.
- Product images are original CSS/SVG-style illustrations, not photography.
- The inspection stopped at its 8-page budget (recorded as a coverage warning); unresolved
  reference destinations (`/blog`, `/about`, `/buying-guide`) are recorded, not invented.
- The builder (`/customize`) and game (`/duka-game`) were not reproduced as products; the new
  site implements browsing, collections, product details and a bag instead.
- No production system was touched and no git commit was created.
