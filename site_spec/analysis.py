"""Deterministic cross-page analysis.

Every rule here is a stated, testable rule rather than an intuition, because the
temptation in cross-page analysis is to invent similarity thresholds and then
present their output as fact. The numeric thresholds are named constants, emitted
into the spec under ``analysis.thresholds``, and pinned by tests:

* ``NAV_SIMILARITY_THRESHOLD = 0.8`` -- a navigation region joins an existing
  group when its link set has Jaccard similarity of at least 0.8 with it. Exact
  matches always group, so the threshold only ever merges near-identical menus
  (an active-item difference, a login/signup swap).
* ``SHARED_TOKEN_RATIO = 0.5`` -- a palette colour or font is "global" when it is
  measured on at least half of the pages that reported any palette at all.

Identical structure never merges pages: duplicate detection only *reports* groups
of pages whose title and every heading match, and the pages themselves stay
separate entries with separate URLs and identifiers.
"""

import hashlib
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED, evidence, fact
from site_inspection.urls import same_origin

from site_spec.normalize import (
    color_key,
    jaccard,
    normalize_label,
    path_segments,
    route_key,
    signature_of,
    slugify,
)

NAV_SIMILARITY_THRESHOLD = 0.8
SHARED_TOKEN_RATIO = 0.5
MAX_COMPONENTS = 40
MAX_CONFLICTS = 25

# Roles sampled by the Phase 2 extractor, in the order a type scale should read.
TYPE_ROLES = ("body", "h1", "h2", "h3", "h4", "p", "a", "button", "input", "li", "label")


@dataclass
class NavGroup:
    """A navigation menu found on one or more pages."""

    key: tuple
    page_ids: list = field(default_factory=list)
    regions: list = field(default_factory=list)
    in_footer: bool = False
    # A header menu and a footer menu are different components even when a site
    # repeats the same links in both; grouping is confined to one region role.
    bucket: str = "nav"

    @property
    def link_count(self):
        return len(self.key)

    @property
    def coverage(self):
        return len(set(self.page_ids))


def _link_target(href, page_url):
    """A link's target: a route for same-origin links, the absolute URL otherwise.

    Collapsing every absolute URL to its path would make ``https://other.example/``
    look like our own ``/``, which is exactly the kind of silent mis-resolution that
    turns an external link into a fabricated internal relationship.

    A same-document fragment link ("Skip to content" -> ``#content``) becomes the
    target ``"#"``. Those links exist on every page but point at a different anchor
    each time; counting them as destinations made identical site-wide menus look
    page-specific, which is how a shared header went undetected.
    """
    if href.startswith("#"):
        return "#"
    if not href.startswith(("http://", "https://")):
        return href
    if page_url and same_origin(href, page_url):
        if urlsplit(href).fragment and route_key(href) == route_key(page_url):
            return "#"
        return route_key(href)
    return href


def _page_nav_regions(page):
    """Navigation regions of a page, with normalized link pairs."""
    regions = []
    page_url = str(page.get("url") or "")
    for region in page.get("structure", {}).get("nav_regions", []) or []:
        pairs = []
        for link in region.get("links", []) or []:
            href = (link.get("href") or "").strip()
            label = normalize_label(link.get("text") or link.get("aria_label") or "")
            if not href:
                continue
            target = _link_target(href, page_url)
            if not label and not target:
                continue
            pairs.append((label, target))
        if not pairs:
            continue
        css = str(region.get("css") or "")
        tag = str(region.get("region") or "")
        regions.append(
            {
                "pairs": pairs,
                "css": css,
                "tag": tag,
                "in_footer": tag == "footer" or "footer" in css.lower(),
            }
        )
    return regions


def nav_groups(pages, identifiers):
    """Group navigation regions across pages by link set (exact, then Jaccard)."""
    exact = {}
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        for region in _page_nav_regions(page):
            bucket = "footer" if region["in_footer"] else "nav"
            key = signature_of(region["pairs"])
            group = exact.setdefault((bucket, key), NavGroup(key=key, bucket=bucket))
            if page_id not in group.page_ids:
                group.page_ids.append(page_id)
            group.regions.append((page_id, region["css"], region["in_footer"]))
            group.in_footer = group.in_footer or region["in_footer"]

    ordered = sorted(exact.values(), key=lambda item: (-item.coverage, -item.link_count, item.key))
    merged = []
    for group in ordered:
        target = None
        for candidate in merged:
            if candidate["group"].bucket != group.bucket:
                continue
            if jaccard(set(candidate["group"].key), set(group.key)) >= NAV_SIMILARITY_THRESHOLD:
                target = candidate
                break
        if target is None:
            merged.append({"group": NavGroup(key=group.key, page_ids=list(group.page_ids),
                                             regions=list(group.regions),
                                             in_footer=group.in_footer, bucket=group.bucket),
                           "similarity": 1.0, "exact": True})
            continue
        host = target["group"]
        for page_id in group.page_ids:
            if page_id not in host.page_ids:
                host.page_ids.append(page_id)
        host.regions.extend(group.regions)
        host.in_footer = host.in_footer or group.in_footer
        # A merged group is similar, not identical: record the weakest match.
        target["exact"] = False
        target["similarity"] = min(
            target["similarity"], jaccard(set(host.key), set(group.key))
        )

    for entry in merged:
        entry["group"].page_ids.sort()
        entry["group"].regions.sort(key=lambda item: (item[0], item[1]))
    return merged


def navigation_components(groups, page_count, identifiers):
    """Turn nav groups into component candidates and pick the primary menu."""
    components = []
    primary = None
    ranked = sorted(
        groups,
        key=lambda entry: (
            -entry["group"].coverage,
            entry["group"].in_footer,
            -entry["group"].link_count,
        ),
    )
    for index, entry in enumerate(ranked):
        group = entry["group"]
        if group.coverage < 2 and page_count > 1:
            continue
        kind = "footer-navigation" if group.in_footer else "navigation"
        component_id = f"nav-footer-{index + 1}" if group.in_footer else f"nav-primary-{index + 1}"
        if primary is None and not group.in_footer:
            primary = (component_id, entry)
        page_id, css, _ = group.regions[0] if group.regions else ("", "", False)
        page_url = _url_for_page_id(page_id, identifiers)
        grouping = (
            fact("identical", BASIS_OBSERVED, evidence=[evidence("link", css or "nav region", page=page_url)])
            if entry["exact"]
            else fact(
                "similar",
                BASIS_INFERRED,
                confidence=round(entry["similarity"], 3),
                evidence=[evidence("link", css or "nav region", page=page_url)],
                note=f"Jaccard {entry['similarity']:.3f} >= {NAV_SIMILARITY_THRESHOLD}",
            )
        )
        components.append(
            {
                "id": component_id,
                "kind": kind,
                "appears_on": list(group.page_ids),
                "labels": [label for label, _ in group.key if label][:12],
                "link_targets": [target for _, target in group.key][:30],
                "link_count": group.link_count,
                "grouping": grouping,
                "evidence": [evidence("link", css or "nav region", page=page_url)],
            }
        )
    return components, primary


def section_components(pages, identifiers):
    """Group repeated section shapes into reusable component candidates."""
    groups = {}
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        for section in page.get("structure", {}).get("sections", []) or []:
            heading = normalize_label(section.get("heading", ""))
            signature = (
                str(section.get("tag") or ""),
                heading,
                tuple(section.get("child_kinds") or []),
            )
            groups.setdefault(signature, []).append((page_id, section))

    components = []
    for signature, members in sorted(groups.items(), key=lambda item: (-len({m[0] for m in item[1]}), item[0])):
        page_ids = sorted({page_id for page_id, _ in members})
        if len(page_ids) < 2:
            continue
        tag, heading, child_kinds = signature
        role = ""
        for _, section in members:
            role_fact = section.get("role") or {}
            role = role_fact.get("value") or ""
            break
        base = slugify(f"{role or tag} {heading}".strip()) or "section"
        component_id = f"section-{base}"
        if any(component["id"] == component_id for component in components):
            continue
        page_id, section = members[0]
        components.append(
            {
                "id": component_id,
                "kind": role or tag or "section",
                "appears_on": page_ids,
                "anatomy": {
                    "tag": tag,
                    "heading": heading,
                    "child_kinds": list(child_kinds),
                },
                "evidence": [
                    evidence(
                        "selector",
                        section.get("css") or tag,
                        page=_url_for_page_id(page_id, identifiers),
                        excerpt=heading,
                    )
                ],
            }
        )
        if len(components) >= MAX_COMPONENTS:
            break
    return components


def _url_for_page_id(page_id, identifiers):
    for url, identifier in identifiers.items():
        if identifier == page_id:
            return url
    return ""


def page_signature(page):
    """What makes two pages the same *content*, for duplicate reporting only."""
    title = normalize_label(page.get("identity", {}).get("title", {}).get("value", ""))
    outline = page.get("structure", {}).get("heading_outline", {}) or {}
    h1 = tuple(
        normalize_label(item.get("text", ""))
        for item in outline.get("items", []) or []
        if item.get("level") == 1
    )
    headings = tuple(
        normalize_label(section.get("heading", ""))
        for section in page.get("structure", {}).get("sections", []) or []
    )
    return (title, h1, headings)


def duplicate_groups(pages, identifiers):
    """Report pages whose title, h1 set and section headings are identical.

    Reported, never merged: distinct URLs stay distinct pages.
    """
    buckets = {}
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        buckets.setdefault(page_signature(page), []).append(page_id)
    groups = []
    for signature, page_ids in sorted(buckets.items()):
        if len(page_ids) < 2:
            continue
        title, h1, headings = signature
        digest = hashlib.sha256("|".join([title, *h1, *headings]).encode("utf-8")).hexdigest()[:12]
        groups.append(
            {
                "signature": digest,
                "page_ids": sorted(page_ids),
                "title": title,
                "h1": list(h1),
                "section_headings": list(headings),
                "basis": "observed",
                "note": "identical title, h1 set and section headings; the pages are reported, not merged",
            }
        )
    return groups


def asset_conflicts(pages, identifiers):
    """Same asset URL described differently on different pages."""
    seen = {}
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        for image in page.get("assets", {}).get("images", []) or []:
            src = (image.get("src") or "").strip()
            if not src:
                continue
            seen.setdefault(src, []).append(
                {
                    "page_id": page_id,
                    "alt": image.get("alt", ""),
                    "natural": list(image.get("natural") or []),
                }
            )
    conflicts = []
    for src in sorted(seen):
        observations = sorted(seen[src], key=lambda item: item["page_id"])
        alts = {item["alt"] for item in observations}
        sizes = {tuple(item["natural"]) for item in observations if any(item["natural"])}
        if len(alts) <= 1 and len(sizes) <= 1:
            continue
        conflicts.append(
            {
                "scope": f"asset:{src}",
                "kind": "asset_description",
                "observations": observations[:8],
                "resolution": "first observation by page id is kept; every value is recorded here",
                "kept": observations[0],
            }
        )
        if len(conflicts) >= MAX_CONFLICTS:
            break
    return conflicts


def page_hierarchy(pages, identifiers):
    """Parent for each page: the page that linked it, else the nearest route ancestor."""
    by_url = {page.get("url", ""): page for page in pages}
    parents = {}
    for page in pages:
        url = page.get("url", "")
        page_id = identifiers.get(url)
        if not page_id:
            continue
        discovered_on = (page.get("discovered_on") or "").strip()
        if discovered_on and discovered_on in identifiers and discovered_on != url:
            parents[page_id] = identifiers[discovered_on]
            continue
        segments = path_segments(url)
        best = None
        for candidate in pages:
            candidate_url = candidate.get("url", "")
            if candidate_url == url:
                continue
            candidate_segments = path_segments(candidate_url)
            if not candidate_segments:
                continue
            if len(candidate_segments) <= len(segments) and segments[: len(candidate_segments)] == candidate_segments:
                if best is None or len(candidate_segments) > len(path_segments(by_url[best]["url"])):
                    best = candidate_url
        parents[page_id] = identifiers.get(best) if best else None

    # A parent that is itself a descendant would be a cycle; break it deterministically.
    for page_id in list(parents):
        seen = {page_id}
        current = parents.get(page_id)
        while current:
            if current in seen:
                parents[page_id] = None
                break
            seen.add(current)
            current = parents.get(current)
    return parents


def route_tree(pages, identifiers):
    """The page inventory as a path tree, independent of link structure."""
    root = {"path": "/", "page_id": None, "children": []}
    nodes = {"/": root}
    for url in sorted({page.get("url", "") for page in pages}):
        page_id = identifiers.get(url)
        if not page_id:
            continue
        segments = path_segments(url)
        if not segments:
            root["page_id"] = page_id
            continue
        current = root
        prefix = ""
        for segment in segments:
            prefix = f"{prefix}/{segment}"
            node = nodes.get(prefix)
            if node is None:
                node = {"path": prefix, "page_id": None, "children": []}
                nodes[prefix] = node
                current["children"].append(node)
            current = node
        current["page_id"] = page_id
    _sort_tree(root)
    return root


def _sort_tree(node):
    node["children"].sort(key=lambda child: child["path"])
    for child in node["children"]:
        _sort_tree(child)


def palette_aggregate(pages, identifiers):
    """Count measured colours across pages, normalised to one spelling each."""
    totals = {}
    per_page = {}
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        colours = {}
        for entry in page.get("styles", {}).get("palette", []) or []:
            key = color_key(entry.get("value", ""))
            if not key:
                continue
            uses = int(entry.get("uses") or 0)
            record = totals.setdefault(key, {"value": key, "uses": 0, "pages": set(), "spellings": set()})
            record["uses"] += uses
            record["pages"].add(page_id)
            record["spellings"].add(str(entry.get("value", "")))
            colours[key] = colours.get(key, 0) + uses
        per_page[page_id] = colours

    entries = []
    for key in sorted(totals, key=lambda item: (-totals[item]["uses"], item)):
        record = totals[key]
        entries.append(
            {
                "value": key,
                "uses": record["uses"],
                "page_count": len(record["pages"]),
                "source_pages": sorted(record["pages"]),
                "measured_as": sorted(record["spellings"]),
            }
        )
    total_pages = len([page_id for page_id in per_page if per_page[page_id]])
    shared = [entry["value"] for entry in entries if total_pages and entry["page_count"] / total_pages >= SHARED_TOKEN_RATIO]
    page_specific = [entry["value"] for entry in entries if entry["value"] not in shared]
    return entries, shared, page_specific, total_pages


def typography_aggregate(pages, identifiers):
    totals = {}
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        for entry in page.get("styles", {}).get("typography", []) or []:
            family = normalize_label(entry.get("value", ""), 200)
            if not family:
                continue
            record = totals.setdefault(family, {"value": family, "uses": 0, "pages": set()})
            record["uses"] += int(entry.get("uses") or 0)
            record["pages"].add(page_id)
    entries = [
        {
            "value": record["value"],
            "uses": record["uses"],
            "page_count": len(record["pages"]),
            "source_pages": sorted(record["pages"]),
        }
        for record in totals.values()
    ]
    entries.sort(key=lambda item: (-item["uses"], item["value"]))
    return entries


def type_scale(pages, identifiers):
    """Typographic roles, taken from computed styles rather than guessed."""
    by_role = {}
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        samples = page.get("styles", {}).get("samples", {}) or {}
        for role in TYPE_ROLES:
            sample = samples.get(role)
            if not isinstance(sample, dict):
                continue
            size = str(sample.get("font_size") or "").strip()
            if not size:
                continue
            candidate = {
                "role": role,
                "size": size,
                "weight": str(sample.get("font_weight") or ""),
                "family": str(sample.get("font_family") or ""),
                "color": str(sample.get("color") or ""),
                "page_id": page_id,
                "css": str(sample.get("css") or ""),
            }
            key = (size, candidate["weight"], candidate["family"])
            bucket = by_role.setdefault(role, {})
            bucket[key] = bucket.get(key, []) + [candidate]

    entries = []
    for role in TYPE_ROLES:
        bucket = by_role.get(role)
        if not bucket:
            continue
        key = sorted(bucket, key=lambda item: (-len(bucket[item]), item))[0]
        observations = bucket[key]
        page_ids = sorted({item["page_id"] for item in observations})
        first = observations[0]
        entries.append(
            {
                "role": role,
                "size": first["size"],
                "weight": first["weight"],
                "family": first["family"],
                "color": first["color"],
                "page_count": len(page_ids),
                "source_pages": page_ids,
                "evidence": [
                    evidence(
                        "computed-style",
                        f"{first['css'] or role} font-size {first['size']} weight {first['weight']}",
                        page=_url_for_page_id(first["page_id"], identifiers),
                    )
                ],
            }
        )
    return entries


def radii_aggregate(pages):
    totals = {}
    for page in pages:
        for entry in page.get("styles", {}).get("radii", []) or []:
            value = str(entry.get("value") or "").strip()
            if not value:
                continue
            totals[value] = totals.get(value, 0) + int(entry.get("uses") or 0)
    return [
        {"value": value, "uses": totals[value]}
        for value in sorted(totals, key=lambda item: (-totals[item], item))
    ]


def media_queries(pages):
    values = set()
    for page in pages:
        for query in page.get("styles", {}).get("media_queries", []) or []:
            text = normalize_label(query, 160)
            if text:
                values.add(text)
    return sorted(values)


def color_role(pages, identifiers, sample_key, attribute):
    """Most common measured colour for one role, with its evidence."""
    counts = {}
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        samples = page.get("styles", {}).get("samples", {}) or {}
        sample = samples.get(sample_key)
        if not isinstance(sample, dict):
            continue
        value = color_key(sample.get(attribute, ""))
        if not value:
            continue
        counts.setdefault(value, []).append(
            {"page_id": page_id, "css": str(sample.get("css") or ""), "measured": sample.get(attribute)}
        )
    if not counts:
        return None
    value = sorted(counts, key=lambda item: (-len(counts[item]), item))[0]
    observations = sorted(counts[value], key=lambda item: item["page_id"])
    first = observations[0]
    return {
        "value": value,
        "page_count": len({item["page_id"] for item in observations}),
        "source_pages": sorted({item["page_id"] for item in observations}),
        "evidence": [
            evidence(
                "computed-style",
                f"{first['css'] or sample_key} {attribute}: {first['measured']}",
                page=_url_for_page_id(first["page_id"], identifiers),
            )
        ],
    }


def analyze(pages, identifiers):
    """Run every cross-page rule once and return the analysis bundle."""
    groups = nav_groups(pages, identifiers)
    nav_components, primary = navigation_components(groups, page_count=len(pages), identifiers=identifiers)
    components = nav_components + section_components(pages, identifiers)

    page_components = {}
    for component in components:
        for page_id in component["appears_on"]:
            page_components.setdefault(page_id, []).append(component["id"])
    for page_id in page_components:
        page_components[page_id].sort()

    palette, shared_colours, page_colours, palette_pages = palette_aggregate(pages, identifiers)
    fonts = typography_aggregate(pages, identifiers)

    return {
        "nav_groups": groups,
        "nav_components": nav_components,
        "primary": primary,
        "components": components,
        "page_components": page_components,
        "duplicates": duplicate_groups(pages, identifiers),
        "conflicts": asset_conflicts(pages, identifiers),
        "parents": page_hierarchy(pages, identifiers),
        "route_tree": route_tree(pages, identifiers),
        "palette": palette,
        "shared_colours": shared_colours,
        "page_colours": page_colours,
        "palette_pages": palette_pages,
        "fonts": fonts,
        "type_scale": type_scale(pages, identifiers),
        "radii": radii_aggregate(pages),
        "media_queries": media_queries(pages),
        "thresholds": {
            "nav_similarity": NAV_SIMILARITY_THRESHOLD,
            "shared_token_ratio": SHARED_TOKEN_RATIO,
            "max_components": MAX_COMPONENTS,
            "max_conflicts": MAX_CONFLICTS,
        },
    }
