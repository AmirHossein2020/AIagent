"""Evidence gathering for entity hypotheses: one implementation, two consumers.

An *entity* is a kind of record a website appears to publish. This module collects
only the evidence an inspection can actually produce, and nothing else:

* a **route family** -- pages nested under one plural prefix (``/posts``,
  ``/posts/new``). A family is a hint about a *kind*, never about storage.
* a **repeated listing** -- a long uniform table or list. A catalogue of 40 cards
  is one observation about a page, not 40 records and not a table schema.
* **navigation** that names the same family, which is a third angle on the same
  page set rather than a new fact.
* an **authoring form** -- a form whose own labels say it creates, edits or
  publishes something. This is the only source of *field* evidence, and it stops
  at evidence: a recorded control proves the control exists, never that a server
  accepts it.

Deliberately absent: identity, uniqueness, ownership, tenancy, lifecycle and
permissions. None of them is visible in a rendered page, so inferring them would
be inventing them.

Both Phase 3 (``site_spec.builder``) and the semantic analyser
(``site_semantics.entities``) build on this module, so a family, a listing or a
field candidate is recognised by exactly one rule in the codebase.

Everything here is pure and order-independent: pages are sorted by identifier
before they are read, families by prefix, and evidence is appended in a fixed
signal order. Two runs over the same normalised evidence therefore produce the
same candidates, in the same order, with the same citations.
"""

import re
from urllib.parse import urlsplit

from core.domain import NAME_RE, RESERVED_FIELD_NAMES, SCALAR_TYPES, singular, snake

# The one authoring-verb rule. ``site_semantics.signals`` reads this constant, so
# the signal catalogue and the hypothesis builder cannot disagree about what an
# authoring control is.
AUTHORING_PATTERN = (
    r"new post|new page|create (?:post|page|article)|edit (?:page|post|article)|"
    r"publish|save changes|delete|حذف|ذخیره|ایجاد"
)
AUTHORING_RE = re.compile(AUTHORING_PATTERN, re.IGNORECASE)

# Signal groups read from the same observation. A route prefix and the sibling
# pages under it come from one route list, so they are one group, not two --
# otherwise a single fact could satisfy the two-group inference rule.
GROUP_FAMILIES = {
    "catalogue_routes": "routes",
    "catalogue_family": "routes",
}

# How many independent groups a candidate needs before it may be called inferred.
MIN_INDEPENDENT_GROUPS = 2
INFERENCE_BASE = 0.42
INFERENCE_GROUP_STEP = 0.12
INFERENCE_WEIGHT_STEP = 0.02
INFERENCE_CAP = 0.90

# Route segments that name a family even when they are not a plural noun.
FAMILY_WORDS = frozenset(
    {
        "products",
        "product",
        "shop",
        "store",
        "collections",
        "categories",
        "catalogue",
        "catalog",
        "rooms",
        "hotels",
        "posts",
        "articles",
        "news",
        "items",
        "books",
        "courses",
        "events",
        "tickets",
    }
)

# Control type -> the field type the project's resource contract supports.
# Anything absent stays unmapped: guessing a type would invent a column.
INPUT_TYPES = {
    "text": "str",
    "email": "str",
    "search": "str",
    "tel": "str",
    "url": "str",
    "password": "str",
    "radio": "str",
    "select": "str",
    "textarea": "text",
    "number": "int",
    "range": "int",
    "checkbox": "bool",
    "date": "date",
    "datetime-local": "datetime",
    "month": "date",
}

# A listing only counts as a repeated structure at these sizes, so three links in
# a footer never look like a catalogue.
LISTING_MIN_ITEMS = 6
LISTING_MIN_ITEMS_IN_FAMILY = 4


def inferred_confidence(independent_groups, score):
    """Confidence for a candidate that two or more independent groups support.

    The one formula in the codebase for this quantity, shared with
    ``site_semantics.classify.evaluate`` so a spec entity and a semantic finding
    can never disagree about the same evidence.
    """
    return min(
        INFERENCE_CAP,
        round(INFERENCE_BASE + INFERENCE_GROUP_STEP * independent_groups + INFERENCE_WEIGHT_STEP * min(score, 10), 2),
    )


# --------------------------------------------------------------------- routes
def segments(route):
    return [part for part in str(route or "").strip("/").split("/") if part]


def family_prefix(route):
    """The plural segment that names a family, or ``""`` when there is none."""
    parts = segments(route)
    for index, segment in enumerate(parts):
        lowered = segment.lower()
        if lowered in FAMILY_WORDS:
            return "/".join(parts[: index + 1])
        if re.fullmatch(r"[a-z]{4,}s", lowered) and not re.fullmatch(r"\d{4}s?", lowered):
            return "/".join(parts[: index + 1])
    return ""


def entity_name(prefix):
    """A resource-contract-valid singular name for a family prefix."""
    tail = str(prefix or "").strip("/").split("/")[-1]
    name = snake(singular(tail))
    if NAME_RE.match(name):
        return name
    fallback = snake(tail)
    return fallback if NAME_RE.match(fallback) else ""


def independent_groups(groups):
    """Collapse groups that rest on the same observation, keeping first order."""
    found = []
    for group in groups or ():
        family = GROUP_FAMILIES.get(group, group)
        if family not in found:
            found.append(family)
    return found


# ---------------------------------------------------------------------- pages
def normalize_pages(pages):
    """Pages sorted by identifier, so callers never depend on crawl order."""
    ordered = [page for page in pages or () if isinstance(page, dict)]
    return sorted(ordered, key=lambda page: (str(page.get("id") or ""), str(page.get("route") or "")))


def form_reference(form):
    """The most specific non-empty reference a form carries.

    A spec form cites the CSS path of the form; a plan form keeps only its own
    identifier. Both are traceable to the recorded element.
    """
    for reference in form.get("evidence") or ():
        if isinstance(reference, dict) and str(reference.get("ref") or "").strip():
            return str(reference["ref"]).strip()
    css = str(form.get("css") or "").strip()
    if css:
        return css
    form_id = str(form.get("id") or "").strip()
    return f"form#{form_id}" if form_id else "form"


def route_families(pages):
    """Map each family prefix to the pages that belong to it, deterministically."""
    families = {}
    for page in normalize_pages(pages):
        prefix = family_prefix(str(page.get("route") or ""))
        if not prefix:
            continue
        families.setdefault(prefix, []).append(page)
    return {
        prefix: sorted(items, key=lambda page: str(page.get("id") or ""))
        for prefix, items in sorted(families.items())
    }


def route_family_routes(families):
    return {str(page.get("route") or "") for items in families.values() for page in items}


def listing_pages(pages, family_routes=()):
    """Pages presenting a long, repeated list of items, with the collection used.

    A page yields at most one listing entry: ten carousels on one page are still
    one page's worth of evidence.
    """
    family_routes = set(family_routes or ())
    found = []
    for page in normalize_pages(pages):
        route = str(page.get("route") or "")
        for collection in page.get("collections") or ():
            if not isinstance(collection, dict):
                continue
            rows = int(collection.get("row_count") or collection.get("item_count") or 0)
            if rows >= LISTING_MIN_ITEMS or (rows >= LISTING_MIN_ITEMS_IN_FAMILY and route in family_routes):
                found.append((page, collection, rows))
                break
    return found


def nav_matches(navigation, prefix):
    """Navigation entries whose destination names ``prefix``'s family."""
    tail = str(prefix or "").strip("/").split("/")[-1].lower()
    if not tail:
        return []
    matches = []
    for item in navigation or ():
        if not isinstance(item, dict):
            continue
        route = str(item.get("route") or item.get("target") or "").lower()
        if f"/{tail}" in route:
            matches.append(item)
    return matches


def _is_api_submission(form):
    """A POST to a JSON API with named controls is a write affordance.

    The authoring labels below are content vocabulary (post, page, article), so a
    form that says "Create order", "Book a room" or "Add member" used to be
    invisible. The action itself is stronger evidence than the noun: a POST to an
    ``/api/`` endpoint is a data submission, not a page request. It stays an
    affordance (rung 2) -- only a confirmed observation makes an operation -- and
    a form carrying a password control is a sign-in, not a write.
    """
    if str(form.get("method") or "").upper() != "POST":
        return False
    action = str(form.get("action_raw") or form.get("action") or "")
    segments = [segment for segment in urlsplit(action).path.lower().split("/") if segment]
    if "api" not in segments:
        return False
    controls = [
        control
        for control in form.get("controls") or ()
        if isinstance(control, dict) and str(control.get("name") or "").strip()
    ]
    if not controls:
        return False
    return not any(str(control.get("type") or "").lower() == "password" for control in controls)


def authoring_forms(pages):
    """Forms on these pages that write: authoring labels, or a JSON API submission."""
    found = []
    for page in normalize_pages(pages):
        for form in page.get("forms") or ():
            if not isinstance(form, dict):
                continue
            labels = [str(form.get("submit_label") or "")]
            labels += [str(control.get("label") or "") for control in form.get("controls") or () if isinstance(control, dict)]
            labels += [str(control.get("button_label") or "") for control in form.get("controls") or () if isinstance(control, dict)]
            if any(AUTHORING_RE.search(label) for label in labels if label) or _is_api_submission(form):
                found.append((page, form))
    return found


def field_candidates(page, form):
    """Fields an observed authoring control supports, plus what could not map.

    Returns ``(fields, unmapped)``. A field is only produced when its name and
    type pass the project's own resource contract, and it always carries the page
    and element reference it came from. Nothing is renamed to fit, and nothing is
    typed by guesswork.
    """
    page_id = str(page.get("id") or "")
    page_url = str(page.get("url") or "")
    reference = form_reference(form)
    excerpt = str(form.get("submit_label") or "")
    fields, unmapped = [], []
    for control in form.get("controls") or ():
        if not isinstance(control, dict):
            continue
        label = str(control.get("label") or "").strip()
        raw_name = str(control.get("name") or "").strip()
        candidate = snake(raw_name or label)
        control_type = str(control.get("type") or "").strip().lower()
        field_type = INPUT_TYPES.get(control_type, "")
        if not candidate:
            unmapped.append({"name": raw_name or label, "reason": "no usable name or label"})
            continue
        if not NAME_RE.match(candidate):
            unmapped.append({"name": raw_name or label, "reason": "not a usable field name"})
            continue
        if candidate in RESERVED_FIELD_NAMES:
            unmapped.append({"name": candidate, "reason": "the name is reserved by the resource contract"})
            continue
        if field_type not in SCALAR_TYPES:
            unmapped.append(
                {
                    "name": candidate,
                    "reason": f"control type {control_type or '<empty>'!r} has no supported field type",
                    "control_type": control_type,
                }
            )
            continue
        control_css = str(control.get("css") or "").strip()
        fields.append(
            {
                "name": candidate,
                "type": field_type,
                "required": bool(control.get("required")),
                "basis": "observed",
                "control_type": control_type,
                "observed_on": page_id,
                "observed_label": label,
                "evidence": [
                    {
                        "kind": "selector" if control_css else "form",
                        "ref": control_css or reference,
                        "page": page_url,
                        "excerpt": (f"{label or raw_name} {control_type}".strip())[:200],
                    }
                ],
            }
        )
    return fields, unmapped
