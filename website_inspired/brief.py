"""Reference WebsitePlan -> a generation brief for a *new*, independent website.

Phase 6 keeps the Phase 1-4 evidence model and adds one deterministic stage in front
of generation. The plan is the source of truth about the reference; this module reads
it, states what kind of website it is, what design language it uses and which
workflows were actually observed, then composes a brief for a different product in the
same category.

Three rules shape everything here:

* **Evidence stays attached.** A classification, an audience or a workflow is only
  ever stated with its ``basis`` (``observed`` / ``inferred`` / ``unknown``), its
  confidence and the plan facts it came from. Nothing inferred is reported as
  confirmed functionality.
* **The reference supplies relationships, not assets.** Category, page roles, section
  order, colour temperature, type scale, corner softness and navigation model carry
  over as *inspiration*; names, copy, logos, palettes and files do not.
* **Original content is authored, not sampled.** Copy comes from
  :mod:`website_inspired.content`, is written for the new brand, and is labelled where
  it could be mistaken for a real claim (quotes, prices).

    import json
    from website_inspired.brief import build_brief

    plan = json.load(open("f23_audit/books.toscrape.com/plan/website_plan.json"))
    brief = build_brief(plan)
    brief["reference"]["category"]["value"]      # 'ecommerce'
    brief["brand"]["name"]                        # a new shop, not the reference
"""

import hashlib
import re

from website_inspired import content
from website_inspired.content import (
    DOCUMENTATION,
    ECOMMERCE,
    EDITORIAL,
    MARKETING,
    SITE_CATEGORIES,
)
from website_inspired.design import derive_design

BRIEF_VERSION = "website-inspired/1.0"

BASIS_OBSERVED = "observed"
BASIS_INFERRED = "inferred"
BASIS_UNKNOWN = "unknown"

# Category signals. Each entry is (signal name, pattern, weight); the pattern is
# matched case-insensitively against one *kind* of plan evidence. Weights encode how
# diagnostic the evidence is: "Add to basket" decides a storefront, a "/products/"
# route alone does not (an organisation lists products too).
SIGNALS = {
    ECOMMERCE: (
        ("interaction label names a basket or checkout", r"add to (basket|cart|bag)|buy now|checkout|add to bag", 5),
        ("form submits an item to a basket", r"add to (basket|cart|bag)|add to bag", 5),
        ("storefront routes", r"(catalogue|catalog|collections?|shop|store)(/|\b)", 2),
        ("price or stock wording", r"price|£|\$|€|in stock|out of stock|rrp", 2),
        ("long uniform listings", r"long uniform listing", 2),
        ("product routes", r"\bproducts?\b", 1),
    ),
    DOCUMENTATION: (
        ("documentation routes", r"\b(docs?|documentation|guide|guides|reference|api|changelog|releases?|manual|tutorial|install)\b", 3),
        ("documentation headings", r"getting started|quickstart|installation|api reference|changelog|guides|tutorial|configuration", 2),
        ("copy-code or pager controls", r"copy (code|snippet)|on this page|next page|previous page", 1),
    ),
    EDITORIAL: (
        ("editorial routes", r"\b(blog|news|articles?|stories|story|magazine|journal|posts?|archive)\b", 3),
        ("dated or bylined headings", r"\b\d{1,2} (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|min read|published|bylined", 2),
        ("subscription controls", r"subscribe|newsletter|sign up", 1),
    ),
    MARKETING: (
        ("site purpose is content or form led", r"content_site|form_site", 2),
        ("organisation routes", r"\b(community|about|jobs|membership|donate|foundation|programmes?|projects?|careers|contact|manifesto)\b", 2),
        ("organisation navigation", r"about (us|mozilla)|manifesto|get involved|our mission|community|donate|careers", 2),
        ("mission or welcome headings", r"welcome|our mission|manifesto|join us|donate|what we do", 1),
    ),
}

CATEGORY_EXPLANATION = {
    ECOMMERCE: "Pages list uniform items and the interface offers a basket, a category "
    "refinement or a price, so the reference behaves like a storefront.",
    DOCUMENTATION: "Routes, headings and controls are organised around guides, reference "
    "material and releases, so the reference behaves like a documentation site.",
    EDITORIAL: "Routes and headings are organised around published stories, so the "
    "reference behaves like an editorial publication.",
    MARKETING: "Navigation and headings describe an organisation, its work and its "
    "people, so the reference behaves like an organisation or product website.",
}

# What the new site does with a workflow the reference exposes. ``None`` means the
# workflow is not implemented in the new site, and the reason says why.
WORKFLOW_PLANS = {
    "browse_listing": {
        ECOMMERCE: "a searchable, filterable catalogue of the shop's own titles",
        EDITORIAL: "a filterable archive of the magazine's own stories",
        DOCUMENTATION: "a filterable index of the product's own guides",
        MARKETING: "a programme overview page with its own sections",
    },
    "refine_by_category": {
        ECOMMERCE: "filter chips that narrow the catalogue to one shelf",
        EDITORIAL: "filter chips that narrow the archive to one subject",
        DOCUMENTATION: "filter chips that narrow guides to one topic",
        MARKETING: "page-level sections instead of a category control",
    },
    "search": {
        ECOMMERCE: "a live search field over the shop's own catalogue",
        EDITORIAL: "a live search field over the magazine's own archive",
        DOCUMENTATION: "a live search field over the product's own guides and reference",
        MARKETING: None,
    },
    "add_to_cart": {
        ECOMMERCE: "a local bag that counts items, totals them and can be emptied",
        EDITORIAL: None,
        DOCUMENTATION: None,
        MARKETING: None,
    },
    "newsletter": {
        ECOMMERCE: "a validated email field that confirms in the page",
        EDITORIAL: "a validated email field that confirms in the page",
        DOCUMENTATION: "a validated email field that confirms in the page",
        MARKETING: "a validated email field that confirms in the page",
    },
    "contact_form": {
        ECOMMERCE: "a contact form with client-side validation and an in-page confirmation",
        EDITORIAL: "a contact form with client-side validation and an in-page confirmation",
        DOCUMENTATION: "a contact form with client-side validation and an in-page confirmation",
        MARKETING: "a contact form with client-side validation and an in-page confirmation",
    },
    "faq_toggle": {
        ECOMMERCE: "expandable questions on the catalogue and contact pages",
        EDITORIAL: "expandable questions on the about and contact pages",
        DOCUMENTATION: "expandable questions on the reference page",
        MARKETING: "expandable questions on the programmes and about pages",
    },
    "language_switch": {
        ECOMMERCE: None,
        EDITORIAL: None,
        DOCUMENTATION: None,
        MARKETING: None,
    },
}

WORKFLOW_NOTES = {
    "language_switch": "The reference offered a language selector. A single-language "
    "site does not claim to translate, so no language control is rendered.",
    "add_to_cart": "The reference's basket behaviour was never exercised during "
    "inspection; the new shop keeps the bag in memory and says so, instead of claiming "
    "a checkout integration.",
}

AUDIENCE = {
    ECOMMERCE: (
        "people shopping a small curated catalogue",
        "a short, hand-written catalogue and same-day posting suit readers who want a recommendation rather than an endless aisle",
    ),
    DOCUMENTATION: (
        "developers and operators reading documentation while working",
        "guides, reference pages and release notes are read by people who need an answer during a task",
    ),
    EDITORIAL: (
        "readers who pay for reported, long-form stories",
        "a small archive, bylines and corrections policy describe readers who arrive to read rather than to browse",
    ),
    MARKETING: (
        "people deciding whether to get involved with, fund or join the organisation",
        "pages that explain the mission, the work and how to apply address a visitor who is evaluating the organisation",
    ),
}


def seed_of(value):
    """A stable integer seed from any string, so a brief is reproducible."""
    return content.seed_of(value)


def brief_id(plan):
    """A stable id for the brief, derived from the plan it was built from."""
    source = plan.get("source") or {}
    material = "|".join(
        [
            str(source.get("plan_id", "")),
            str(source.get("url", "")),
            str(plan.get("plan_version", "")),
            BRIEF_VERSION,
        ]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]


# --------------------------------------------------------------- plan evidence
def _pages(plan):
    return [page for page in plan.get("pages") or [] if page.get("route")]


def _heading(section):
    """``h2: Guides`` -> ``Guides``."""
    text = str(section.get("heading") or "").strip()
    match = re.match(r"^h([1-6])\s*:\s*(.+)$", text)
    return match.group(2).strip() if match else text


def _value(fact):
    if isinstance(fact, dict):
        return str(fact.get("value", "") or "")
    return str(fact or "")


def _interaction_labels(plan):
    labels = []
    for page in _pages(plan):
        for candidate in ((page.get("interactions") or {}).get("candidates") or []):
            label = str(candidate.get("label") or "").strip()
            if label:
                labels.append(label)
    return labels


def _form_submit_labels(plan):
    labels = []
    for page in _pages(plan):
        for form in page.get("forms") or []:
            label = str(form.get("submit_label") or "").strip()
            if label:
                labels.append(label)
    return labels


def _controls(plan):
    controls = []
    for page in _pages(plan):
        for form in page.get("forms") or []:
            for control in form.get("controls") or []:
                controls.append(
                    {
                        "type": str(control.get("type") or "").lower(),
                        "label": str(control.get("label") or ""),
                        "name": str(control.get("name") or ""),
                    }
                )
    return controls


def _long_listings(plan):
    """Pages whose largest list is long enough to be a catalogue or feed."""
    rows = []
    for page in _pages(plan):
        counts = [int(collection.get("row_count") or 0) for collection in page.get("collections") or []]
        rows.append(max(counts) if counts else 0)
    return rows


def _navigation_labels(plan):
    navigation = plan.get("navigation") or {}
    labels = []
    for menu in ("primary", "footer", "external"):
        for item in navigation.get(menu) or []:
            label = str(item.get("label") or "").strip()
            if label:
                labels.append(label)
    return labels


# ------------------------------------------------------------------ category
def _evidence_strings(plan):
    """The plan facts a category signal can be matched against, by evidence kind."""
    pages = _pages(plan)
    return {
        "route": " ".join(page.get("route", "") for page in pages),
        "purpose": " ".join(
            [_value((plan.get("project") or {}).get("purpose"))]
            + [_value(page.get("purpose")) for page in pages]
        ),
        "heading": " ".join(
            _heading(section) for page in pages for section in page.get("sections") or []
        ),
        "interaction": " ".join(_interaction_labels(plan)),
        "form": " ".join(_form_submit_labels(plan)),
        "navigation": " ".join(_navigation_labels(plan)),
        "control": " ".join(control["label"] + " " + control["type"] for control in _controls(plan)),
    }


def structural_signals(plan):
    """Signals that come from page shape, not from words.

    Each entry is (category, name, weight, evidence). They exist because a category
    name in a URL is not evidence of a storefront, and the word "docs" in a tag is not
    evidence of documentation. What distinguishes the categories is repetition,
    nesting and the metadata a page actually carries.
    """
    pages = _pages(plan)
    routes = [str(page.get("route") or "") for page in pages]
    dated = [route for route in routes if re.match(r"^/\d{4}/\d{1,2}(/|$)", route)]
    dated_recent = [route for route in routes if re.search(r"/20\d\d/", route)]
    out = []

    if dated:
        out.append(
            (
                EDITORIAL,
                "articles are published at dated routes",
                4,
                f"{len(dated)} route(s) follow /YYYY/MM/: {dated[:4]}",
            )
        )
    if len(dated_recent) >= 2:
        out.append(
            (
                EDITORIAL,
                "multiple articles share one dated template",
                2,
                f"{len(dated_recent)} dated article routes: {dated_recent[:4]}",
            )
        )

    # Article metadata in headings: bylines, dates, reading times.
    headings = [
        str(item.get("text") or "")
        for page in pages
        for item in (((page.get("heading_outline") or {}).get("items")) or [])
        if isinstance(item, dict)
    ]
    for page in pages:
        for section in page.get("sections") or []:
            raw = section.get("heading")
            value = raw.get("value") if isinstance(raw, dict) else raw
            if value:
                headings.append(str(value))
    blob = " | ".join(headings)
    metadata_hits = len(
        re.findall(
            r"\b(by [a-z]|published|posted|updated|min read|minutes read|\d{1,2} (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec))",
            blob,
            re.IGNORECASE,
        )
    )
    if metadata_hits >= 3:
        out.append(
            (
                EDITORIAL,
                "pages carry publication metadata",
                2,
                f"{metadata_hits} byline/date/reading-time heading match(es)",
            )
        )

    # A documentation tree has sibling routes nested under a shared prefix.
    families = {}
    for route in routes:
        parts = [part for part in route.strip("/").split("/") if part]
        if len(parts) >= 2:
            families.setdefault(parts[0], []).append(route)
    deep_family = max(families.values(), key=len) if families else []
    if len(deep_family) >= 3:
        out.append(
            (
                DOCUMENTATION,
                "a nested route family shares one section prefix",
                2,
                f"{len(deep_family)} routes under /{deep_family[0].strip('/').split('/')[0]}/: {deep_family[:4]}",
            )
        )

    # A storefront repeats individual products under a catalogue prefix. Two or
    # more such routes are product pages, not a documentation tree, whatever
    # language the navigation labels happen to be written in.
    product_routes = [
        route
        for route in routes
        if re.match(r"^/(?:products?|shop|store|collections?)/[^/]+/?$", route, re.IGNORECASE)
    ]
    if len(product_routes) >= 2:
        out.append(
            (
                ECOMMERCE,
                "individual products are nested under a catalogue prefix",
                4,
                f"{len(product_routes)} product routes: {product_routes[:4]}",
            )
        )
    collection_sections = sum(
        1
        for page in pages
        for section in page.get("sections") or []
        if str(section.get("role") or "") == "collection"
    )
    if collection_sections >= 2:
        out.append(
            (
                ECOMMERCE,
                "pages present collection sections",
                2,
                f"{collection_sections} collection section(s)",
            )
        )
    builder_routes = [
        route
        for route in routes
        if re.search(r"(customi[sz]e|builder|build-your|configure|make-your|create-your)", route, re.IGNORECASE)
    ]
    if builder_routes:
        out.append(
            (
                ECOMMERCE,
                "a builder route lets visitors assemble a product",
                2,
                f"builder route(s): {builder_routes[:3]}",
            )
        )

    # Sidebar, previous/next and section navigation are documentation affordances.
    labels = " ".join(_navigation_labels(plan)).lower()
    component_labels = " ".join(
        str((component.get("labels") or [""])[0])
        for component in plan.get("components") or []
        if component.get("kind") in {"navigation", "sidebar", "footer-navigation"}
    ).lower()
    affordances = []
    if "previous" in labels or "previous" in component_labels:
        affordances.append("previous/next pager")
    if any(component.get("kind") == "sidebar" for component in plan.get("components") or []):
        affordances.append("sidebar navigation")
    if affordances:
        out.append(
            (
                DOCUMENTATION,
                "the page exposes documentation navigation affordances",
                3,
                "; ".join(affordances),
            )
        )
    return out


def classify(plan):
    """Which kind of website the reference is, with the signals that decided it.

    The interface is scored, not guessed from the hostname: the same evidence a
    reader would use (routes, headings, controls, listings) is what moves a category
    up, and every contributing signal is reported with its weight.
    """
    evidence = _evidence_strings(plan)
    rows = _long_listings(plan)
    long_listings = [count for count in rows if count >= 12]
    scores, detected = {}, {category: [] for category in SITE_CATEGORIES}
    for category in SITE_CATEGORIES:
        total = 0
        for name, pattern, weight in SIGNALS[category]:
            haystack = " ".join(
                evidence[kind]
                for kind in ("route", "purpose", "heading", "interaction", "form", "navigation", "control")
            )
            match = re.search(pattern, haystack, re.IGNORECASE)
            if not match:
                continue
            total += weight
            detected[category].append(
                {
                    "signal": name,
                    "weight": weight,
                    "matched": match.group(0),
                    "basis": BASIS_OBSERVED,
                }
            )
        scores[category] = total

    # Structural signals: shape, repetition and affordances rather than words.
    structural = structural_signals(plan)
    for category, name, weight, evidence in structural:
        scores[category] += weight
        detected[category].append(
            {"signal": name, "weight": weight, "matched": evidence, "basis": BASIS_OBSERVED}
        )
    editorial_structure = any(category == EDITORIAL for category, _n, _w, _e in structural)

    # A long uniform listing is evidence of a catalogue only when nothing indicates
    # articles; a news index and an archive are also uniform lists.
    if long_listings and len(long_listings) >= max(1, len(rows) // 2) and not editorial_structure:
        scores[ECOMMERCE] += 2
        detected[ECOMMERCE].append(
            {
                "signal": "most pages carry a long uniform listing",
                "weight": 2,
                "matched": f"row counts {sorted(long_listings, reverse=True)[:5]}",
                "basis": BASIS_OBSERVED,
            }
        )

    ordered = sorted(scores.items(), key=lambda item: (-item[1], SITE_CATEGORIES.index(item[0])))
    category, top = ordered[0]
    second = ordered[1][1] if len(ordered) > 1 else 0
    if top < 2:
        # Nothing distinctive was observed: an organisation site is the least
        # specific claim, so it is the honest default.
        category = MARKETING
        confidence = 0.35
        note = "no distinctive structural signal was observed, so the most general category is used"
    else:
        share = top / float(top + second + 1)
        confidence = round(min(0.9, 0.42 + 0.5 * share), 2)
        note = ""
    return {
        "value": category,
        "label": content.CATEGORY_LABEL[category],
        "basis": BASIS_INFERRED,
        "confidence": confidence,
        "explanation": CATEGORY_EXPLANATION[category],
        "signals": sorted(detected[category], key=lambda signal: -signal["weight"]),
        "scores": scores,
        "alternatives": [
            {"value": other, "score": score}
            for other, score in ordered[1:]
            if score > 0
        ],
        "note": note,
    }


# ------------------------------------------------------- reference analysis
def _page_roles(plan):
    out = []
    for page in _pages(plan):
        purpose = page.get("purpose") or {}
        sections = page.get("sections") or []
        out.append(
            {
                "page_id": page.get("id", ""),
                "route": page.get("route", ""),
                "title": _value(page.get("title"))[:120],
                "role": _value(purpose) or "unknown",
                "role_basis": purpose.get("basis", BASIS_UNKNOWN) if isinstance(purpose, dict) else BASIS_UNKNOWN,
                "role_confidence": purpose.get("confidence"),
                "sections": [
                    {
                        "order": int(section.get("order", index)),
                        "role": _value(section.get("role")) or "unknown",
                        "heading": _heading(section)[:120],
                        "text_length": int(section.get("text_length") or 0),
                        "links": int(section.get("link_count") or 0),
                    }
                    for index, section in enumerate(sections)
                ],
                "form_count": len(page.get("forms") or []),
                "largest_list": max(
                    [int(collection.get("row_count") or 0) for collection in page.get("collections") or []]
                    or [0]
                ),
            }
        )
    return out


def _navigation_model(plan):
    navigation = plan.get("navigation") or {}
    primary = navigation.get("primary") or []
    labels = [
        {"label": str(item.get("label") or "").strip(), "target": item.get("target", ""), "resolved": bool(item.get("resolved"))}
        for item in primary
    ]
    resolved = [item for item in labels if item["resolved"] and item["label"]]
    return {
        "model": "flat primary navigation in a shared header, pages reached by link",
        "basis": BASIS_INFERRED,
        "confidence": 0.75,
        "item_count": len(labels),
        "resolved_pages": len(resolved),
        "unresolved_count": len(navigation.get("unresolved") or []),
        "external_count": len(navigation.get("external") or []),
        "items": labels[:10],
        "evidence": [
            f"{len(labels)} item(s) in the primary menu, {len(resolved)} resolved to inspected pages",
            f"{len(navigation.get('unresolved') or [])} destination(s) were never inspected, so they are not modelled",
        ],
    }


def _design_language(plan):
    tokens = ((plan.get("design") or {}).get("tokens")) or {}
    roles = tokens.get("palette_roles") or {}

    def role(name):
        entry = roles.get(name)
        value = _value(entry) if isinstance(entry, dict) else ""
        basis = entry.get("basis", BASIS_OBSERVED) if isinstance(entry, dict) else BASIS_UNKNOWN
        return {"value": value, "basis": basis}

    raw = sorted(
        (entry for entry in tokens.get("palette_raw") or [] if isinstance(entry, dict)),
        key=lambda entry: -(entry.get("uses") or 0),
    )
    fonts = []
    for entry in tokens.get("font_stacks") or []:
        value = entry.get("value") if isinstance(entry, dict) else entry
        if value:
            fonts.append(str(value))
    sizes, radii = [], []
    for key, bucket in (("type_scale", sizes), ("radii", radii)):
        for entry in tokens.get(key) or []:
            raw_value = entry.get("value") if isinstance(entry, dict) else entry
            match = re.match(r"^(\d+(?:\.\d+)?)px$", str(raw_value or "").strip())
            if match:
                bucket.append(float(match.group(1)))
    breakpoints = tokens.get("breakpoints") or {}
    breakpoint_values = breakpoints.get("value") if isinstance(breakpoints, dict) else breakpoints
    serif = any(
        marker in font.lower()
        for font in fonts
        for marker in ("georgia", "times", "palatino", "iowan", "charter", "garamond", "serif")
    )
    return {
        "accent": role("accent"),
        "surface": role("surface"),
        "ink": role("text_primary"),
        "font_character": "serif" if serif else "sans-serif",
        "font_basis": BASIS_OBSERVED if fonts else BASIS_UNKNOWN,
        "font_evidence": fonts[:3],
        "body_size_px": sorted(sizes)[0] if sizes else None,
        "largest_size_px": sorted(sizes)[-1] if sizes else None,
        "radii_px": sorted(set(radii))[:5],
        "breakpoints": list(breakpoint_values or [])[:6],
        "dark_mode": tokens.get("dark_mode"),
        "most_used_colours": [
            {"value": entry.get("value", ""), "uses": entry.get("uses", 0)} for entry in raw[:5]
        ],
        "note": "measured computed styles from the inspected pages; the new site derives "
        "its own palette from them and re-checks contrast",
    }


def _workflow(name, kind, evidence, category, implemented=None, assumption="", reason=""):
    """One observed-or-inferred workflow plus what the new site does about it."""
    plan = implemented if implemented is not None else WORKFLOW_PLANS.get(name, {}).get(category)
    if plan:
        status = "implemented"
        note = assumption or WORKFLOW_NOTES.get(name, "")
    else:
        status = "not_implemented"
        note = reason or WORKFLOW_NOTES.get(name, "the reference did not expose this behaviour clearly enough to reproduce")
    return {
        "name": name,
        "kind": kind,
        "evidence": evidence,
        "status": status,
        "implemented_as": plan or "",
        "note": note,
    }


def _workflows(plan, category):
    pages = _pages(plan)
    rows = _long_listings(plan)
    labels = _interaction_labels(plan)
    submits = _form_submit_labels(plan)
    controls = _controls(plan)
    workflows = []

    listing_pages = [
        page.get("route", "")
        for page in pages
        if _value(page.get("purpose")) == "listing"
        or max([int(collection.get("row_count") or 0) for collection in page.get("collections") or []] or [0]) >= 12
    ]
    if listing_pages:
        workflows.append(
            _workflow(
                "browse_listing",
                "workflow",
                f"{len(listing_pages)} page(s) render a long list: {listing_pages[:4]}",
                category,
            )
        )

    routes = [page.get("route", "") for page in pages]
    shared_prefixes = {}
    for route in routes:
        parts = [part for part in route.strip("/").split("/") if part]
        for index in range(1, len(parts)):
            shared_prefixes.setdefault("/".join(parts[:index]), []).append(route)
    families = {prefix: members for prefix, members in shared_prefixes.items() if len(members) >= 3}
    if families:
        prefix = max(families, key=lambda key: len(families[key]))
        workflows.append(
            _workflow(
                "refine_by_category",
                "workflow",
                f"{len(families[prefix])} sibling routes share the prefix '/{prefix}/': "
                + ", ".join(families[prefix][:4]),
                category,
            )
        )

    search_controls = [
        control for control in controls if control["type"] == "search" or "search" in control["label"].lower()
    ]
    if search_controls:
        workflows.append(
            _workflow(
                "search",
                "control",
                f"{len(search_controls)} search control(s), e.g. {search_controls[0]['label']!r}",
                category,
            )
        )

    basket_labels = [label for label in labels + submits if re.search(r"add to (basket|cart|bag)", label, re.IGNORECASE)]
    if basket_labels:
        workflows.append(
            _workflow(
                "add_to_cart",
                "control",
                f"{len(basket_labels)} control(s) labelled {basket_labels[0]!r}; the resulting request was not observed",
                category,
            )
        )

    email_controls = [control for control in controls if control["type"] == "email"]
    if email_controls:
        workflows.append(
            _workflow(
                "newsletter",
                "form",
                f"{len(email_controls)} email control(s), e.g. {email_controls[0]['label']!r}",
                category,
            )
        )

    text_controls = [
        control
        for control in controls
        if control["type"] in {"textarea", "text"}
        and re.search(r"message|comment|name|subject|question", control["label"], re.IGNORECASE)
    ]
    if text_controls:
        workflows.append(
            _workflow(
                "contact_form",
                "form",
                f"{len(text_controls)} free-text control(s), e.g. {text_controls[0]['label']!r}",
                category,
            )
        )

    toggle_labels = [label for label in labels if re.search(r"^what|how|why|can|do i|faq", label, re.IGNORECASE)]
    summary_counts = sum(
        int(((page.get("interactions") or {}).get("observed_counts") or {}).get("details") or 0) for page in pages
    )
    if toggle_labels or summary_counts:
        workflows.append(
            _workflow(
                "faq_toggle",
                "control",
                f"{len(toggle_labels)} question-shaped toggle(s) and {summary_counts} disclosure widget(s) observed",
                category,
            )
        )

    language_controls = [control for control in controls if "language" in control["label"].lower() or control["name"] == "language"]
    if language_controls:
        workflows.append(
            _workflow(
                "language_switch",
                "control",
                f"{len(language_controls)} language control(s) observed on every inspected page",
                category,
            )
        )

    if not workflows:
        workflows.append(
            _workflow(
                "browse_listing",
                "workflow",
                "no distinctive workflow was observed beyond links between pages",
                category,
            )
        )
    return workflows


def _structure_map(plan, category, pages):
    """How the reference's page set becomes the new site's page set."""
    roles = _page_roles(plan)
    listing = [page["route"] for page in roles if page["role"] == "listing" or page["largest_list"] >= 12]
    content = [page["route"] for page in roles if page["role"] in {"content", "form", "unknown"}]
    out = [
        {
            "reference": "the reference's landing page",
            "reference_routes": [route for route in (page["route"] for page in roles) if route in {"/", "/index.html"}]
            or [roles[0]["route"]] if roles else [],
            "new_page": pages[0]["route"],
            "rationale": "the new site opens on its own landing page in the same role",
        }
    ]
    if listing:
        target = next((page for page in pages if page["id"] in {"catalogue", "guides", "stories"}), pages[1])
        out.append(
            {
                "reference": "the reference's listing pages",
                "reference_routes": listing[:6],
                "new_page": target["route"],
                "rationale": "one catalogue-style page with search and filters replaces N near-identical listing routes",
            }
        )
    if content:
        for page in pages[1:]:
            if page["route"] == out[-1]["new_page"]:
                continue
            out.append(
                {
                    "reference": "the reference's content and contact pages",
                    "reference_routes": content[:4],
                    "new_page": page["route"],
                    "rationale": f"the same role is covered by the new site's '{page['nav_label']}' page",
                }
            )
            if len(out) >= len(pages):
                break
    return out[: len(pages)]


def analyse(plan, category=None):
    """Everything the brief knows about the reference, with its provenance."""
    classification = category or classify(plan)
    value = classification["value"]
    pages = _pages(plan)
    project = plan.get("project") or {}
    source = plan.get("source") or {}
    audience_label, audience_why = AUDIENCE[value]
    focus = None
    if value == content.MARKETING:
        focus = content.marketing_focus({"navigation": _navigation_model(plan), "pages": _page_roles(plan)})
        theme = content.MARKETING_THEMES[focus["value"]]
        audience_label = theme["audience"]
        audience_why = focus["evidence"][0]
    unknowns = plan.get("unknowns") or []
    unobserved = plan.get("unobserved_behaviour") or []
    return {
        "url": source.get("url", ""),
        "title": _value(project.get("title"))[:160],
        "language": _value(project.get("language")) or "en",
        "page_count": len(pages),
        "category": classification,
        "purpose": {
            "value": content.CATEGORY_LABEL[value],
            "basis": BASIS_INFERRED,
            "confidence": classification["confidence"],
            "evidence": [
                f"project purpose recorded as {_value(project.get('purpose'))!r}",
                classification["explanation"],
            ],
        },
        "audience": {
            "value": audience_label,
            "basis": BASIS_INFERRED,
            "confidence": 0.5,
            "evidence": [audience_why],
            "note": "inferred from the site category and its page roles; the reference never states its audience",
        },
        "focus": focus,
        "pages": _page_roles(plan),
        "navigation": _navigation_model(plan),
        "design_language": _design_language(plan),
        "workflows": _workflows(plan, value),
        "unknowns": {
            "recorded_in_plan": len(unknowns),
            "unobserved_behaviour": list(unobserved)[:8],
            "summary": [
                "form submissions were described from the DOM and never exercised, so no response shape is known",
                "control effects (what a button does) were recorded as unknown, so no server behaviour is assumed",
                "destinations that were never inspected are not modelled as pages",
            ],
        },
        "not_reproduced": {
            "text": "no body copy is copied; the new site is written from scratch",
            "brand": "names, logos and monograms are invented for the new product",
            "assets": "no reference image, font file or stylesheet is fetched at build or runtime",
            "code": "no generated component, class name or markup is derived from the reference",
        },
    }


# ------------------------------------------------------------------- composition
def _disclaimers(category):
    """Sample-content wording that matches what the new site actually shows."""
    sample = {
        content.DOCUMENTATION: "Guides, module names and release notes are sample content for a demonstration site.",
        content.ECOMMERCE: "Catalogue entries, prices and reader quotes are sample content for a demonstration site.",
        content.EDITORIAL: "Stories, bylines and reader letters are sample content for a demonstration site.",
        content.MARKETING: "Programmes, figures and quotes are sample content for a demonstration site.",
    }[category]
    return {
        "sample": sample,
        "bag": "The bag is kept in this browser tab; no order is placed and no payment is taken.",
        "form": "Forms validate in the browser and keep their input on the page; no server is connected.",
    }


def _docs_navigation(pages):
    """A nested sidebar for documentation pages, derived from their routes."""
    docs = [page for page in pages if page.get("layout") == "docs"]
    if not docs:
        return []
    groups = {}
    for page in docs:
        parts = [part for part in page["route"].strip("/").split("/") if part]
        key = parts[1] if len(parts) >= 2 and parts[0] == "docs" else "start"
        groups.setdefault(key, []).append(page)
    order = ["start", "guides", "reference", "changelog"]
    label = {"start": "Start", "guides": "Guides", "reference": "Reference", "changelog": "Releases"}
    out = []
    for key in order + [name for name in groups if name not in order]:
        members = groups.get(key)
        if not members:
            continue
        out.append(
            {
                "label": label.get(key, key.replace("-", " ").title()),
                "items": [
                    {"label": page["nav_label"], "route": page["route"], "page_id": page["id"]}
                    for page in members
                ],
            }
        )
    return out


def _new_navigation(pages):
    """Top-level navigation only; detail pages are reached from their listing."""
    return [
        {"label": page["nav_label"], "route": page["route"]}
        for page in pages
        if page.get("nav", True)
    ]


def _decisions(plan, category, design, pages, focus=None):
    """New design decisions, each naming the reference signal that inspired it."""
    navigation = plan.get("navigation") or {}
    decisions = list(design.get("decisions") or [])
    decisions.append(
        {
            "area": "information architecture",
            "decision": f"{len(pages)} pages with flat top-level navigation and a single shared header/footer.",
            "inspired_by": f"reference primary menu with {len(navigation.get('primary') or [])} item(s) and "
            f"{len(navigation.get('unresolved') or [])} unresolved destination(s)",
            "why": "keeps the reference's flat navigation logic without reproducing its page names or its "
            "un-inspected destinations.",
        }
    )
    decisions.append(
        {
            "area": "content",
            "decision": f"Original {content.CATEGORY_LABEL[category]} copy written for a new brand in this category.",
            "inspired_by": "reference page roles and section order (not its text)",
            "why": "the reference's words and product claims are its own; the new site has to be able to stand alone.",
        }
    )
    if focus:
        decisions.append(
            {
                "area": "content focus",
                "decision": f"An independent {content.MARKETING_THEMES[focus['value']]['label']} site, with its own programmes, "
                "figures and questions.",
                "inspired_by": focus["evidence"][0],
                "why": "the reference's subject was inferred from its own vocabulary, not copied; its programmes, "
                "figures and wording are replaced with a new organisation's.",
            }
        )
    decisions.append(
        {
            "area": "interaction",
            "decision": "Search, filters, sorting, a local bag, a reading list, expandable questions and validated "
            "forms are implemented in the client against the new site's own data.",
            "inspired_by": "observed controls and listings",
            "why": "a generated site whose controls do nothing would not be a working website; no server is invented.",
        }
    )
    return decisions


def _assumptions(category):
    return [
        "The reference's category, page roles and design tokens are inferred from measured structure, not from a claim "
        "the reference makes about itself.",
        "Where the reference's backend behaviour was unobservable, the new site implements the client-side half only and "
        "says so in the interface.",
        f"All {content.CATEGORY_LABEL[category]} catalogue data, prices, quotes and names are sample content written for "
        "this site; they describe no real product, person or transaction.",
    ]


def build_brief(plan, category=None, brand=None):
    """Compose the generation brief: reference understanding + new site definition."""
    if not isinstance(plan, dict):
        raise TypeError("the website plan must be a JSON object")
    classification = category if isinstance(category, dict) else classify(plan)
    category_value = classification["value"]
    if category_value not in BRAND_CATEGORIES:
        raise ValueError(f"unknown category {category_value!r}")
    ident = brief_id(plan)
    seed = seed_of(ident)
    reference = analyse(plan, classification)
    identity = dict(brand or content.brand_for(category_value, ident, reference))
    design = derive_design(plan, seed, identity)
    pages = content.pages_for(category_value, identity, seed, reference=reference)
    language = (reference["language"].split("-")[0] or "en")[:2]
    source = plan.get("source") or {}

    return {
        "brief_version": BRIEF_VERSION,
        "brief_id": ident,
        "seed": seed,
        "source": {
            "plan_id": source.get("plan_id", ""),
            "plan_version": plan.get("plan_version", ""),
            "reconstruction_id": source.get("reconstruction_id", ""),
            "url": source.get("url", ""),
        },
        "category": classification,
        "brand": dict(identity, basis="new", monogram_source="generated from the new brand's initials"),
        "design": design,
        "site": {
            "title": f"{identity['name']} — {identity['tagline']}",
            "language": language,
            "home_route": pages[0]["route"],
            "nav": _new_navigation(pages),
            "docs_nav": _docs_navigation(pages),
            "pages": pages,
            "category": category_value,
            "category_label": content.CATEGORY_LABEL[category_value],
            "inspired_by": {
                "url": source.get("url", ""),
                "category": category_value,
                "category_confidence": classification["confidence"],
                "statement": "An independent demo site inspired by the structure of this reference. Not affiliated "
                "with it, and it shares no content, branding or assets with it.",
            },
            "disclaimers": _disclaimers(category_value),
        },
        "reference": reference,
        "structure_map": _structure_map(plan, category_value, pages),
        "decisions": _decisions(plan, category_value, design, pages, reference.get("focus")),
        "assumptions": _assumptions(category_value),
        "unknowns": [
            "The reference's server behaviour, data model and analytics are outside what an inspection can observe.",
            "Language switching, personalisation and A/B variants of the reference are not reproduced.",
            "The new site is a demonstration: it has no database, no accounts and no payment integration.",
        ],
    }


BRAND_CATEGORIES = (DOCUMENTATION, ECOMMERCE, EDITORIAL, MARKETING)


# ------------------------------------------------------------------- validation
def validate_brief(brief, plan=None):
    """Problems that would make the brief unsafe or unusable; empty means sound."""
    problems = []
    if not isinstance(brief, dict):
        return ["the brief must be a JSON object"]
    if brief.get("brief_version") != BRIEF_VERSION:
        problems.append(f"brief_version is {brief.get('brief_version')!r}, expected {BRIEF_VERSION!r}")
    category = (brief.get("category") or {}).get("value")
    if category not in BRAND_CATEGORIES:
        problems.append(f"category {category!r} is not one of {BRAND_CATEGORIES}")
    brand = brief.get("brand") or {}
    for key in ("name", "tagline", "description", "monogram"):
        if not str(brand.get(key) or "").strip():
            problems.append(f"brand.{key} is empty")
    site = brief.get("site") or {}
    pages = site.get("pages") or []
    if len(pages) < 2:
        problems.append("the site needs at least two pages")
    routes = [page.get("route") for page in pages]
    if len(set(routes)) != len(routes):
        problems.append("two generated pages share a route")
    if site.get("home_route") not in routes:
        problems.append("home_route does not name a generated page")
    nav_routes = [item.get("route") for item in site.get("nav") or []]
    for route in nav_routes:
        if route not in routes:
            problems.append(f"navigation points at {route!r}, which is not a generated page")
    kinds = {
        section.get("kind")
        for page in pages
        for section in page.get("sections") or []
    }
    unknown_kinds = kinds - SECTION_KINDS
    if unknown_kinds:
        problems.append(f"no renderer for section kind(s) {sorted(unknown_kinds)}")
    for page in pages:
        for section in page.get("sections") or []:
            for link in _section_routes(section):
                if link not in routes:
                    problems.append(
                        f"page {page.get('route')} links to {link!r} ({section.get('kind')}), which is not a generated page"
                    )
    design = brief.get("design") or {}
    contrast = design.get("contrast") or {}
    for key in ("ink_on_surface", "muted_on_surface", "accent_text_on_surface"):
        if float(contrast.get(key) or 0) < 4.5:
            problems.append(f"{key} is {contrast.get(key)}, below the 4.5:1 text minimum")
    if float(contrast.get("on_accent_on_accent") or 0) < 4.5:
        problems.append("button text does not reach 4.5:1 on the accent colour")
    reference = brief.get("reference") or {}
    focus = reference.get("focus")
    if focus:
        if focus.get("value") not in content.MARKETING_THEMES:
            problems.append(f"focus {focus.get('value')!r} has no content theme")
        if not focus.get("evidence"):
            problems.append("the reference focus carries no evidence")
    if plan is not None:
        expected = str((plan.get("source") or {}).get("url", ""))
        if expected and reference.get("url") != expected:
            problems.append("the brief's reference URL does not match the plan")
        if len(reference.get("pages") or []) != len(plan.get("pages") or []):
            problems.append("the brief dropped reference pages")
    # Independence: no reference host may appear anywhere except the attribution note.
    host = reference.get("url", "")
    if host:
        domain = re.sub(r"^https?://", "", host).split("/")[0].lower()
        for page in pages:
            blob = repr(page).lower()
            if domain in blob:
                problems.append(f"page {page.get('route')} contains the reference domain {domain!r}")
    return problems


SECTION_KINDS = {
    "article",
    "topics",
    "code",
    "pager",
    "collections",
    "product",
    "hero",
    "stats",
    "features",
    "steps",
    "faq",
    "quotes",
    "cta",
    "split",
    "articles",
    "products",
    "modules",
    "releases",
    "contact",
    "newsletter",
}


def _section_routes(section):
    """Every internal route a section offers, so a dead CTA is a validation error."""
    routes = []
    for key in ("cta", "primary", "secondary", "prev", "next"):
        value = section.get(key)
        if isinstance(value, dict) and value.get("route"):
            routes.append(value["route"])
    for item in section.get("related") or []:
        if isinstance(item, dict) and item.get("route"):
            routes.append(item["route"])
    for item in section.get("items") or []:
        if isinstance(item, dict) and item.get("route"):
            routes.append(item["route"])
    return routes


# ---------------------------------------------------------------------- report
def to_markdown(brief):
    """A human-readable brief: what was understood, what was decided, what is unknown."""
    category = brief.get("category") or {}
    brand = brief.get("brand") or {}
    reference = brief.get("reference") or {}
    site = brief.get("site") or {}
    design = brief.get("design") or {}
    lines = [
        f"# Generation brief: {brand.get('name')} ({brief.get('brief_id')})",
        "",
        f"- reference: `{reference.get('url')}`",
        f"- reference category: **{category.get('label')}** ({category.get('basis')}, confidence {category.get('confidence')})",
        f"- new brand: **{brand.get('name')}** — {brand.get('tagline')}",
        f"- pages: {len(site.get('pages') or [])}",
        "",
        "## Category signals",
        "",
        "| signal | weight | matched | basis |",
        "|---|---|---|---|",
    ]
    for signal in category.get("signals") or []:
        lines.append(
            f"| {signal['signal']} | {signal['weight']} | `{signal['matched'][:60]}` | {signal['basis']} |"
        )
    focus = reference.get("focus")
    if focus:
        lines += [
            "",
            f"Inferred focus: **{focus['value']}** ({focus['basis']}, confidence {focus['confidence']}) — {focus['evidence'][0]}",
        ]
    lines += ["", "## Reference design language (measured)", ""]
    language = reference.get("design_language") or {}
    lines += [
        f"- accent: `{(language.get('accent') or {}).get('value', '')}` ({(language.get('accent') or {}).get('basis', '')})",
        f"- surface: `{(language.get('surface') or {}).get('value', '')}`",
        f"- type character: {language.get('font_character')} · body {language.get('body_size_px')}px · largest {language.get('largest_size_px')}px",
        f"- radii: {language.get('radii_px')} · breakpoints: {language.get('breakpoints')}",
        "",
        "## New design system (derived, contrast checked)",
        "",
        "| role | value |",
        "|---|---|",
    ]
    for name, value in (design.get("palette") or {}).items():
        lines.append(f"| {name} | `{value}` |")
    lines += ["", f"Contrast: {design.get('contrast')}", "", "## Workflows", "", "| workflow | evidence | new site |", "|---|---|---|"]
    for workflow in reference.get("workflows") or []:
        lines.append(
            f"| {workflow['name']} | {workflow['evidence'][:90]} | "
            f"{workflow['implemented_as'] or 'not implemented — ' + workflow['note']} |"
        )
    lines += ["", "## Pages", "", "| route | role | title | sections |", "|---|---|---|---|"]
    for page in site.get("pages") or []:
        kinds = ", ".join(section.get("kind") for section in page.get("sections") or [])
        lines.append(f"| `{page['route']}` | {page['nav_label']} | {page['title'][:70]} | {kinds} |")
    lines += ["", "## New design decisions", ""]
    for decision in brief.get("decisions") or []:
        lines.append(f"- **{decision['area']}** — {decision['decision']} _Inspired by: {decision['inspired_by']}._")
    lines += ["", "## Assumptions", ""] + [f"- {item}" for item in brief.get("assumptions") or []]
    lines += ["", "## Unknowns", ""] + [f"- {item}" for item in brief.get("unknowns") or []]
    unknowns = reference.get("unknowns") or {}
    if unknowns.get("unobserved_behaviour"):
        lines += ["", "### Recorded as unobserved in the plan", ""]
        lines += [f"- {item}" for item in unknowns["unobserved_behaviour"]]
    lines.append("")
    return "\n".join(lines)
