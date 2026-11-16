"""Turn the reference's measured design language into a new, accessible design system.

The reference supplies *relationships*: which colour carries emphasis, how large the type
scale is, how round the corners are, how wide the reading column is. It does not supply the
new site's palette. So the accent hue is shifted, the neutrals are re-derived from it, and
every pair that will be rendered together is checked against WCAG contrast before it is
allowed into the stylesheet.

Every value here is a **new design decision** that cites the reference signal it was
inspired by, so the brief can show what came from the observation and what came from the
designer.
"""

import re

from website_plan.frontend import contrast_ratio, parse_colour

MIN_TEXT_CONTRAST = 4.5
MIN_LARGE_TEXT_CONTRAST = 3.0

DEFAULT_BASE = 16.0

# Where the reference accent's hue is, there is a new brand's hue nearby.
HUE_SHIFT = {0: 18, 1: 26, 2: 12}


def _clamp(value, low, high):
    return max(low, min(high, value))


def rgb_to_hsl(colour):
    red, green, blue = (channel / 255 for channel in colour[:3])
    high, low = max(red, green, blue), min(red, green, blue)
    lightness = (high + low) / 2
    delta = high - low
    if delta == 0:
        return 0.0, 0.0, lightness
    saturation = delta / (1 - abs(2 * lightness - 1)) if lightness not in (0, 1) else 0.0
    if high == red:
        hue = ((green - blue) / delta) % 6
    elif high == green:
        hue = (blue - red) / delta + 2
    else:
        hue = (red - green) / delta + 4
    return hue * 60, saturation, lightness


def hsl_to_rgb(hue, saturation, lightness):
    hue = hue % 360
    chroma = (1 - abs(2 * lightness - 1)) * saturation
    second = chroma * (1 - abs((hue / 60) % 2 - 1))
    third = lightness - chroma / 2
    if hue < 60:
        red, green, blue = chroma, second, 0
    elif hue < 120:
        red, green, blue = second, chroma, 0
    elif hue < 180:
        red, green, blue = 0, chroma, second
    elif hue < 240:
        red, green, blue = 0, second, chroma
    elif hue < 300:
        red, green, blue = second, 0, chroma
    else:
        red, green, blue = chroma, 0, second
    return tuple(round((channel + third) * 255) for channel in (red, green, blue)) + (1.0,)


def hex_of(colour):
    return "#{:02x}{:02x}{:02x}".format(*colour[:3])


def rgba_of(colour, alpha):
    return f"rgba({colour[0]}, {colour[1]}, {colour[2]}, {alpha})"


def mix(first, second, weight):
    """``weight`` of ``first`` over ``second``; deterministic, no colour library."""
    return tuple(round(first[index] * weight + second[index] * (1 - weight)) for index in range(3)) + (1.0,)


def readable_on(surface, candidates=((255, 255, 255, 1.0), (17, 20, 24, 1.0))):
    """The candidate with the best contrast against ``surface``."""
    return max(candidates, key=lambda candidate: contrast_ratio(candidate, surface))


def _ensure_contrast(colour, surface, minimum, darker=True):
    """Walk lightness until ``colour`` reaches ``minimum`` contrast on ``surface``."""
    hue, saturation, lightness = rgb_to_hsl(colour)
    step = -0.03 if darker else 0.03
    for _ in range(40):
        if contrast_ratio(colour, surface) >= minimum:
            return colour
        lightness = _clamp(lightness + step, 0.04, 0.96)
        colour = hsl_to_rgb(hue, saturation, lightness)
    return colour


def _reference_accent(tokens):
    roles = tokens.get("palette_roles") or {}
    accent = roles.get("accent") if isinstance(roles.get("accent"), dict) else {}
    parsed = parse_colour(accent.get("value"))
    if parsed:
        return parsed, "reference accent colour"
    raw = sorted(
        (entry for entry in tokens.get("palette_raw") or [] if isinstance(entry, dict)),
        key=lambda entry: -(entry.get("uses") or 0),
    )
    for entry in raw:
        candidate = parse_colour(entry.get("value"))
        if candidate and max(candidate[:3]) - min(candidate[:3]) > 40:
            return candidate, "most-used chromatic colour in the reference"
    return (55, 118, 171, 1.0), "no chromatic reference colour; default hue"


def _reference_surface(tokens):
    roles = tokens.get("palette_roles") or {}
    surface = roles.get("surface") if isinstance(roles.get("surface"), dict) else {}
    return parse_colour(surface.get("value")), "reference surface colour"


def _reference_radii(tokens):
    values = []
    for entry in tokens.get("radii") or []:
        raw = entry.get("value") if isinstance(entry, dict) else entry
        match = re.match(r"^(\d+(?:\.\d+)?)px$", str(raw or "").strip())
        if match:
            values.append(float(match.group(1)))
    return values


def _reference_base_size(tokens):
    for key in ("type_scale", "font_sizes"):
        entries = tokens.get(key) or []
        sizes = []
        for entry in entries:
            raw = entry.get("value") if isinstance(entry, dict) else entry
            match = re.match(r"^(\d+(?:\.\d+)?)px$", str(raw or "").strip())
            if match:
                sizes.append(float(match.group(1)))
        if sizes:
            sizes.sort()
            body = next((size for size in sizes if size >= 14), sizes[-1])
            return body
    return DEFAULT_BASE


def _reference_breakpoints(tokens):
    """The narrowest and widest declared breakpoints, as plain pixel values."""
    values = []
    block = tokens.get("breakpoints") or {}
    entries = block.get("value") if isinstance(block, dict) else block
    for entry in entries or []:
        for match in re.finditer(r"(\d+)px", str(entry)):
            values.append(int(match.group(1)))
    values = sorted({value for value in values if 320 <= value <= 1600})
    if not values:
        return {"mobile": 640, "tablet": 960}
    return {"mobile": values[0], "tablet": values[-1] if len(values) > 1 else 960}


def derive_design(plan, seed, brand):
    """A complete design system, plus the decisions it makes."""
    tokens = ((plan.get("design") or {}).get("tokens")) or {}
    decisions = []

    accent_source, accent_note = _reference_accent(tokens)
    accent_hue, accent_sat, accent_light = rgb_to_hsl(accent_source)
    shift = HUE_SHIFT[seed % len(HUE_SHIFT)]
    accent = hsl_to_rgb(accent_hue + shift, _clamp(accent_sat, 0.45, 0.85), _clamp(accent_light, 0.32, 0.52))
    decisions.append(
        {
            "area": "colour",
            "decision": f"New brand accent at hue {round((accent_hue + shift) % 360)}° ({hex_of(accent)}), "
            f"shifted {shift}° from the reference's emphasis colour.",
            "inspired_by": accent_note,
            "why": "Keeps the reference's colour temperature while giving the new site its own identity.",
        }
    )

    reference_surface, surface_note = _reference_surface(tokens)
    base_surface = reference_surface or (255, 255, 255, 1.0)
    # ``mix(first, second, weight)`` is ``weight`` of ``first`` over ``second``, so
    # every call below reads as "a little of X over Y". A tilted mix here is what
    # turned a white reference surface into a brown one in the first draft.
    surface = mix((255, 255, 255, 1.0), base_surface, 0.9)
    surface = mix(accent, surface, 0.04)
    raised = mix((255, 255, 255, 1.0), surface, 0.55)
    sunken = mix(accent, surface, 0.07)

    # Ink is a near-black *tinted* with the brand hue (18% accent, not 86%): body text
    # has to read as text, and the accent belongs in the fill and link roles.
    ink = _ensure_contrast(mix(accent, (18, 22, 28, 1.0), 0.18), surface, MIN_TEXT_CONTRAST)
    muted = _ensure_contrast(mix(ink, surface, 0.62), surface, MIN_TEXT_CONTRAST, darker=True)
    # Two accent roles, because one colour cannot do both jobs: the fill keeps the
    # brand hue (its own text is contrast checked against it), while links and accent
    # text are walked until they are readable on the surface.
    # A button fill has to carry white text even when the reference's accent is light.
    accent = _ensure_contrast(accent, (255, 255, 255, 1.0), MIN_TEXT_CONTRAST)
    on_accent = _ensure_contrast(readable_on(accent), accent, MIN_TEXT_CONTRAST, darker=False)
    accent_text = _ensure_contrast(accent, surface, MIN_TEXT_CONTRAST)
    border = rgba_of(mix(ink, surface, 0.72), 0.28)
    decisions.append(
        {
            "area": "colour",
            "decision": "Neutral surfaces and ink are re-derived from the new accent, not copied from the reference.",
            "inspired_by": surface_note,
            "why": "The reference's measured pairs included white-on-white text; every pair used here is contrast checked.",
        }
    )

    success = _ensure_contrast((21, 115, 71, 1.0), surface, MIN_TEXT_CONTRAST)
    danger = _ensure_contrast((160, 40, 40, 1.0), surface, MIN_TEXT_CONTRAST)
    warning = _ensure_contrast((140, 92, 10, 1.0), surface, MIN_TEXT_CONTRAST)

    base = _reference_base_size(tokens)
    ratio = 1.25
    steps = [round(base * (ratio ** exponent), 1) for exponent in range(-2, 5)]
    sizes = {
        "xs": max(11.0, steps[0]),
        "sm": steps[1],
        "md": steps[2],
        "lg": steps[3],
        "xl": steps[4],
        "2xl": steps[5],
        "3xl": steps[6],
    }
    decisions.append(
        {
            "area": "typography",
            "decision": f"Modular type scale from a {base:g}px body size at a 1.25 ratio, with a variable display size.",
            "inspired_by": "reference type scale" if tokens.get("type_scale") else "default 16px body size",
            "why": "Reproduces the reference's reading comfort without reusing its font stack or sizes verbatim.",
        }
    )

    radii = _reference_radii(tokens)
    radius_base = _clamp(sum(radii) / len(radii), 4.0, 18.0) if radii else 12.0
    design = {
        "palette": {
            "ink": hex_of(ink),
            "muted": hex_of(muted),
            "surface": hex_of(surface),
            "raised": hex_of(raised),
            "sunken": hex_of(sunken),
            "accent": hex_of(accent),
            "accent_text": hex_of(accent_text),
            "accent_soft": rgba_of(accent, 0.12),
            "on_accent": hex_of(on_accent),
            "border": border,
            "success": hex_of(success),
            "danger": hex_of(danger),
            "warning": hex_of(warning),
        },
        "radii": {
            "sm": f"{max(2, round(radius_base * 0.45))}px",
            "md": f"{round(radius_base)}px",
            "lg": f"{round(radius_base * 1.75)}px",
            "pill": "999px",
        },
        "typography": {
            "body": _font_stack(tokens, brand),
            "display": _display_stack(tokens, brand),
            "sizes": {name: f"{size:g}px" for name, size in sizes.items()},
        },
        "space": {name: f"{value}px" for name, value in (("xs", 4), ("sm", 8), ("md", 16), ("lg", 24), ("xl", 40), ("2xl", 64))},
        "layout": {
            "measure": "76rem",
            "reading": "68ch",
            "breakpoints": _reference_breakpoints(tokens),
        },
        "decisions": decisions,
        "contrast": {
            "ink_on_surface": round(contrast_ratio(ink, surface), 2),
            "muted_on_surface": round(contrast_ratio(muted, surface), 2),
            "on_accent_on_accent": round(contrast_ratio(on_accent, accent), 2),
            "accent_text_on_surface": round(contrast_ratio(accent_text, surface), 2),
            "accent_fill_is_decorative": True,
        },
    }
    decisions.append(
        {
            "area": "shape",
            "decision": f"{round(radius_base)}px corner radius, derived from the reference's corner samples.",
            "inspired_by": f"{len(radii)} measured radius value(s)" if radii else "no measured radius",
            "why": "Keeps the reference's softness while standardising it to a usable scale.",
        }
    )
    return design


SERIF_STACK = 'Georgia, "Iowan Old Style", Charter, "Palatino Linotype", serif'
SANS_STACK = 'Inter, "Segoe UI", system-ui, -apple-system, Helvetica, Arial, sans-serif'
# Used when the reference itself asks for Inter: the new site keeps a sans character
# but must not render in the reference's own first family.
ALT_SANS_STACK = '"Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif'
# Used when the reference's own first family is a system alias we would otherwise share.
PLAIN_SANS_STACK = 'Inter, "Segoe UI", Roboto, Helvetica, Arial, sans-serif'
# Named serif families only. "serif" is deliberately absent as a marker: it is a
# substring of "sans-serif", which would make every sans-serif reference serif.
SERIF_MARKERS = ("georgia", "times", "palatino", "iowan", "charter", "garamond", "book antiqua", "hoefler")


def _reference_fonts(tokens):
    """The reference's font stacks, most-used first.

    Order matters: a single serif accent in a sans-serif site must not flip the whole
    new site to serif, so only the stack the reference actually sets its body text in
    is allowed to decide the type character.
    """
    entries = list(tokens.get("font_stacks") or [])
    entries.sort(
        key=lambda entry: -int((entry or {}).get("uses") or 0) if isinstance(entry, dict) else 0
    )
    stacks = []
    for entry in entries:
        raw = entry.get("value") if isinstance(entry, dict) else entry
        if raw:
            stacks.append(str(raw))
    return stacks


def _families_in(stack):
    return [part.strip().strip("\"'") for part in str(stack).split(",") if part.strip()]


def _font_stack(tokens, brand):
    """Keep the reference's serif/sans *character* using widely installed families.

    The reference's own font files are not copied and not requested: the stack names
    families that ship with common systems, so the new site renders consistently and
    has no network dependency.
    """
    fonts = _reference_fonts(tokens)
    for stack in fonts[:1]:
        if _is_serif(stack):
            return SERIF_STACK
    first = (_families_in(fonts[0])[0].lower() if fonts else "")
    if first == "inter":
        return ALT_SANS_STACK
    if first in {"-apple-system", "system-ui", "blinkmacsystemfont"}:
        return PLAIN_SANS_STACK
    return SANS_STACK


def _display_stack(tokens, brand):
    for stack in _reference_fonts(tokens)[:1]:
        if _is_serif(stack):
            return SERIF_STACK
    return SANS_STACK


def _is_serif(stack):
    """Whether the reference's body stack asks for a serif face.

    The last family in a stack is the generic fallback, and ``sans-serif`` contains
    the word ``serif``: the generic is checked for equality instead of by substring.
    """
    families = [family.lower() for family in _families_in(stack)]
    for family in families:
        if family in ("serif",):
            return True
        if family == "sans-serif" or family.startswith("sans"):
            continue
        if any(marker in family for marker in SERIF_MARKERS):
            return True
    return False


def css_variables(design):
    """The design system as custom properties, in one deterministic block."""
    palette = design["palette"]
    radii = design["radii"]
    sizes = design["typography"]["sizes"]
    lines = [":root {"]
    for name, value in palette.items():
        lines.append(f"  --color-{name.replace('_', '-')}: {value};")
    for name, value in radii.items():
        lines.append(f"  --radius-{name}: {value};")
    for name, value in sizes.items():
        lines.append(f"  --text-{name}: {value};")
    for name, value in design["space"].items():
        lines.append(f"  --space-{name}: {value};")
    lines.append(f"  --font-body: {design['typography']['body']};")
    lines.append(f"  --font-display: {design['typography']['display']};")
    lines.append(f"  --measure: {design['layout']['measure']};")
    lines.append(f"  --reading: {design['layout']['reading']};")
    lines.append("}")
    return "\n".join(lines)
