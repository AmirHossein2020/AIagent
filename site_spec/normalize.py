"""Deterministic normalisation used by the spec builder.

Everything here is pure and order-independent: given the same inspection input,
the same identifiers, colour keys and similarity values come out. That is what
makes "two builds of one inspection are byte-identical" a testable property
rather than a hope.

Nothing in this module invents data. ``color_key`` normalises a *measured* colour
to one spelling so it can be counted across pages; an unparseable value is
returned verbatim rather than dropped.
"""

import re
from urllib.parse import urlsplit

from site_inspection.urls import UrlRejected, canonicalize

_SLUG_RE = re.compile(r"[^a-z0-9]+")
_RGB_RE = re.compile(
    r"rgba?\(\s*([0-9.]+)\s*[,\s]\s*([0-9.]+)\s*[,\s]\s*([0-9.]+)\s*(?:[,/]\s*([0-9.]+)\s*)?\)"
)
_HEX_RE = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")

# A deliberately tiny table: only colours that appear in `computedStyle` output.
NAMED_COLOURS = {
    "black": "#000000",
    "white": "#ffffff",
    "red": "#ff0000",
    "green": "#008000",
    "blue": "#0000ff",
    "gray": "#808080",
    "grey": "#808080",
    "transparent": "",
}


def slugify(text, limit=48):
    """Lowercase ASCII slug; never empty."""
    slug = _SLUG_RE.sub("-", str(text or "").lower()).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug[:limit].strip("-")


def route_key(url):
    """Path plus query: the part of a URL that identifies a page on one origin."""
    parts = urlsplit(str(url or ""))
    path = parts.path or "/"
    return f"{path}?{parts.query}" if parts.query else path


def path_of(url):
    return route_key(url).split("?", 1)[0]


def path_segments(url):
    path = path_of(url)
    return [segment for segment in path.split("/") if segment]


def canonical_or_none(url):
    """Canonical form of a discovered link, or ``None`` if it is not a page URL."""
    try:
        return canonicalize(url)
    except UrlRejected:
        return None


def page_ids(urls, limit=48):
    """Stable, unique, readable page identifiers.

    Derived from the route, not from crawl order, so adding a page to a crawl does
    not renumber the others. URLs are processed in sorted order, so collisions
    (``/about`` and ``/about/``, or ``/search?q=a`` and ``/search?q=b``) resolve to
    the same suffixes on every build.
    """
    identifiers = {}
    taken = set()
    for url in sorted(set(urls)):
        route = route_key(url)
        slug = slugify(route.replace("/", "-"))
        base = f"page-{slug}" if slug else "page-root"
        candidate = base
        suffix = 2
        while candidate in taken:
            candidate = f"{base}-{index_suffix(suffix)}"
            suffix += 1
        identifiers[url] = candidate
        taken.add(candidate)
    return identifiers


def index_suffix(number):
    return str(number)


def color_key(value):
    """One spelling per colour, so cross-page counting is meaningful."""
    text = str(value or "").strip()
    if not text:
        return ""
    lowered = text.lower()
    if lowered in NAMED_COLOURS:
        return NAMED_COLOURS[lowered]
    match = _RGB_RE.match(lowered)
    if match:
        red, green, blue = (int(round(float(part))) for part in match.group(1, 2, 3))
        alpha = float(match.group(4)) if match.group(4) is not None else 1.0
        if alpha >= 0.999:
            return f"#{red:02x}{green:02x}{blue:02x}"
        return f"rgba({red}, {green}, {blue}, {alpha:.2f})"
    match = _HEX_RE.match(lowered)
    if match:
        digits = match.group(1)
        if len(digits) == 3:
            digits = "".join(character * 2 for character in digits)
        return "#" + digits.lower()
    return text


def normalize_label(text, limit=80):
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


def jaccard(left, right):
    """Similarity of two sets; 0.0 when either is empty."""
    left, right = set(left), set(right)
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def signature_of(items):
    """A sorted, hashable form of a label set (order-independent)."""
    return tuple(sorted(items))


def unique_in_order(values):
    seen = set()
    kept = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        kept.append(value)
    return kept
