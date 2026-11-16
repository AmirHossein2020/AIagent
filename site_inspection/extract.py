"""Generic DOM extraction, written for pages this project has never seen.

Nothing here knows about the generated application's shell, its tabs or its field
contracts -- that is F19's assertion layer, and reusing it would have required the
inspected site to look like our own output.

One ``page.evaluate`` call returns plain JSON. Every element it names carries a
CSS path, because a CSS path is what makes a claim checkable: "there is a search
form" is an opinion, ``form[action='/search/'] > input[name=q]`` is evidence.

Measured values are returned plainly (a count is a measurement). Obtained
interpretations -- a section's role, a rendering classification, an interaction
candidate -- are wrapped as ``inferred`` facts with a confidence by the Python
side, never presented as observations.
"""

import json

from site_inspection.model import (
    BASIS_INFERRED,
    BASIS_OBSERVED,
    BASIS_UNKNOWN,
    PageRecord,
    evidence,
    fact,
)

# The in-page payload. Bounded (samples, not everything), defensive (each branch
# is wrapped so one hostile page cannot break the whole extraction), and free of
# any reference to our own application's DOM.
PAGE_FACTS_JS = r"""
() => {
  const LIMIT_HEADINGS = 40;
  const LIMIT_LINKS = 40;
  const LIMIT_SAMPLES = 12;
  const LIMIT_SECTIONS = 14;
  const MAX_ELEMENTS = 900;

  const safe = (fn, fallback) => { try { const v = fn(); return v === undefined ? fallback : v; } catch (e) { return fallback; } };
  const text = (el, n = 140) => safe(() => (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, n), "");
  const attr = (el, name) => safe(() => el.getAttribute(name) || "", "");
  const norm = (value) => String(value || "").replace(/\s+/g, " ").trim();

  const cssPath = (el) => {
    if (!el || el.nodeType !== 1) return "";
    const parts = [];
    let node = el;
    let guard = 0;
    while (node && node.nodeType === 1 && guard < 8) {
      const tag = node.tagName.toLowerCase();
      const parent = node.parentElement;
      if (!parent) { parts.unshift(tag); break; }
      const siblings = Array.prototype.filter.call(parent.children, c => c.tagName === node.tagName);
      const index = siblings.indexOf(node) + 1;
      parts.unshift(siblings.length > 1 ? `${tag}:nth-of-type(${index})` : tag);
      node = parent;
      guard += 1;
    }
    return parts.join(" > ");
  };

  const visible = (el) => safe(() => {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return rect.width > 1 && rect.height > 1 && style.visibility !== "hidden" && style.display !== "none" && style.opacity !== "0";
  }, false);

  const labelOf = (el) => safe(() => {
    if (el.labels && el.labels.length) {
      const labelText = text(el.labels[0], 80);
      if (labelText) return labelText;
    }
    const aria = attr(el, "aria-label");
    if (aria) return norm(aria).slice(0, 80);
    const labelledBy = attr(el, "aria-labelledby");
    if (labelledBy) {
      const target = document.getElementById(labelledBy.split(/\s+/)[0]);
      if (target) return text(target, 80);
    }
    const placeholder = attr(el, "placeholder");
    if (placeholder) return norm(placeholder).slice(0, 80);
    const title = attr(el, "title");
    if (title) return norm(title).slice(0, 80);
    const value = attr(el, "value");
    return value ? norm(value).slice(0, 80) : "";
  }, "");

  const styleOf = (el) => safe(() => {
    const s = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    return {
      font_family: s.fontFamily,
      font_size: s.fontSize,
      font_weight: s.fontWeight,
      line_height: s.lineHeight,
      color: s.color,
      background_color: s.backgroundColor,
      border_radius: s.borderTopLeftRadius,
      display: s.display,
      padding: s.padding,
      margin: s.margin,
      max_width: s.maxWidth,
      letter_spacing: s.letterSpacing,
      text_align: s.textAlign,
      width: Math.round(rect.width),
      height: Math.round(rect.height),
    };
  }, null);

  const roleHint = (el) => {
    // The element's own tag (or explicit role) is evidence; a class name is a
    // guess. Tags first, so a <header> is never reported as "content".
    const tagRoles = {
      HEADER: "header", NAV: "navigation", MAIN: "main", FOOTER: "footer",
      ASIDE: "sidebar", FORM: "form", TABLE: "collection", UL: "collection",
      OL: "collection", DIALOG: "dialog", SECTION: "",
    };
    const explicit = attr(el, "role").toLowerCase();
    if (explicit) return explicit;
    const byTag = tagRoles[el.tagName];
    if (byTag) return byTag;
    const token = `${el.tagName} ${attr(el, "class")} ${attr(el, "id")}`.toLowerCase();
    const rules = [
      ["hero", /hero|banner|jumbotron|masthead/],
      ["cards", /cards?|grid|tiles?|features?/],
      ["sidebar", /sidebar|aside|rail/],
      ["collection", /list|table|results|feed|gallery/],
      ["form", /form|signup|subscribe|search/],
      ["navigation", /nav|menu|breadcrumb|pagination/],
      ["footer", /footer|legal|copyright/],
      ["cta", /cta|call-to-action|download|get-started/],
    ];
    for (const [role, pattern] of rules) if (pattern.test(token)) return role;
    return "content";
  };

  const sectionOf = (el, index) => ({
    index,
    tag: el.tagName.toLowerCase(),
    css: cssPath(el),
    role_hint: roleHint(el),
    aria_role: attr(el, "role"),
    heading: safe(() => {
      const heading = el.querySelector("h1, h2, h3, h4");
      return heading ? `${heading.tagName.toLowerCase()}: ${text(heading, 110)}` : "";
    }, ""),
    text_length: safe(() => (el.innerText || "").replace(/\s+/g, " ").trim().length, 0),
    link_count: safe(() => el.querySelectorAll("a[href]").length, 0),
    child_kinds: safe(() => {
      const kinds = [];
      for (const child of el.children) {
        const tag = child.tagName.toLowerCase();
        if (kinds.indexOf(tag) === -1) kinds.push(tag);
      }
      return kinds.slice(0, 10);
    }, []),
    has_form: safe(() => el.querySelectorAll("form").length > 0, false),
    has_table: safe(() => el.querySelectorAll("table").length > 0, false),
    has_image: safe(() => el.querySelectorAll("img, svg, picture").length > 0, false),
    visible: visible(el),
  });

  const controlOf = (el) => {
    const item = {
      tag: el.tagName.toLowerCase(),
      type: el.type ? String(el.type).toLowerCase() : "",
      name: attr(el, "name"),
      id: attr(el, "id"),
      label: labelOf(el),
      required: !!safe(() => el.required, false),
      disabled: !!safe(() => el.disabled, false),
      readonly: !!safe(() => el.readOnly, false),
      placeholder: attr(el, "placeholder"),
      autocomplete: attr(el, "autocomplete"),
      pattern: attr(el, "pattern"),
      min: attr(el, "min"),
      max: attr(el, "max"),
      minlength: attr(el, "minlength"),
      maxlength: attr(el, "maxlength"),
      multiple: !!safe(() => el.multiple, false),
      checked: !!safe(() => el.checked, false),
      css: cssPath(el),
    };
    if (item.tag === "select") {
      item.options = safe(() => Array.prototype.slice.call(el.options, 0, 20).map(option => ({
        value: option.value,
        label: norm(option.text).slice(0, 60),
        selected: option.selected,
      })), []);
    }
    if (item.tag === "textarea") {
      item.rows = attr(el, "rows");
      item.cols = attr(el, "cols");
    }
    if (item.tag === "button" || item.type === "submit") {
      item.button_label = text(el, 60) || attr(el, "value");
    }
    return item;
  };

  const formOf = (form, index) => ({
    index,
    css: cssPath(form),
    id: attr(form, "id"),
    name: attr(form, "name"),
    action_raw: attr(form, "action"),
    action: safe(() => form.action || "", ""),
    method: (attr(form, "method") || "get").toUpperCase(),
    enctype: attr(form, "enctype"),
    novalidate: !!safe(() => form.noValidate, false),
    controls: safe(() => Array.prototype.filter.call(form.elements, el =>
      ["INPUT", "SELECT", "TEXTAREA", "BUTTON"].indexOf(el.tagName) !== -1
    ).slice(0, 24).map(controlOf), []),
  });

  const tableOf = (table, index) => ({
    index,
    css: cssPath(table),
    caption: safe(() => { const c = table.querySelector("caption"); return c ? text(c, 100) : ""; }, ""),
    columns: safe(() => Array.prototype.slice.call(
      table.querySelectorAll("thead th, tr:first-child th"), 0, 12
    ).map(th => text(th, 60)), []),
    row_count: safe(() => table.querySelectorAll("tr").length, 0),
    has_thead: safe(() => !!table.querySelector("thead"), false),
    sample_row: safe(() => {
      const rows = table.querySelectorAll("tbody tr");
      const row = rows.length ? rows[0] : table.querySelectorAll("tr")[1];
      if (!row) return [];
      return Array.prototype.slice.call(row.children, 0, 10).map(cell => text(cell, 60));
    }, []),
    has_links: safe(() => table.querySelectorAll("a[href]").length > 0, false),
  });

  const listOf = (list, index) => ({
    index,
    css: cssPath(list),
    kind: list.tagName.toLowerCase(),
    item_count: safe(() => list.children.length, 0),
    in_nav: safe(() => !!list.closest("nav, header, footer"), false),
    item_shape: safe(() => {
      const first = list.children[0];
      if (!first) return [];
      const kinds = [];
      for (const child of first.children) {
        const tag = child.tagName.toLowerCase();
        if (kinds.indexOf(tag) === -1) kinds.push(tag);
      }
      return kinds.slice(0, 8);
    }, []),
    sample_item: safe(() => { const first = list.children[0]; return first ? text(first, 100) : ""; }, ""),
    has_links: safe(() => list.querySelectorAll("a[href]").length > 0, false),
  });

  const linkOf = (anchor) => ({
    text: text(anchor, 90),
    href: safe(() => anchor.href || "", ""),
    rel: attr(anchor, "rel"),
    aria_label: attr(anchor, "aria-label"),
    css: cssPath(anchor),
    in_nav: safe(() => !!anchor.closest("nav, header, footer"), false),
    visible: visible(anchor),
  });

  const imageOf = (image) => ({
    src: safe(() => image.currentSrc || image.src || "", ""),
    src_attr: attr(image, "src"),
    srcset: attr(image, "srcset"),
    alt: attr(image, "alt"),
    loading: attr(image, "loading"),
    natural_width: safe(() => image.naturalWidth, 0),
    natural_height: safe(() => image.naturalHeight, 0),
    width_attr: attr(image, "width"),
    height_attr: attr(image, "height"),
    css: cssPath(image),
    visible: visible(image),
  });

  const palette = {};
  const fonts = {};
  const fontSizes = {};
  const radii = {};
  const examined = Array.prototype.slice.call(
    document.querySelectorAll(
      "body, header, nav, main, section, article, footer, aside, a, button, h1, h2, h3, h4, p, li, table, th, td, input, select, textarea, label, form, div"
    ),
    0,
    MAX_ELEMENTS
  );
  for (const el of examined) {
    const style = safe(() => getComputedStyle(el), null);
    if (!style) continue;
    for (const value of [style.color, style.backgroundColor]) {
      if (value && value !== "rgba(0, 0, 0, 0)" && value !== "transparent") {
        palette[value] = (palette[value] || 0) + 1;
      }
    }
    if (style.fontFamily) fonts[style.fontFamily] = (fonts[style.fontFamily] || 0) + 1;
    if (style.fontSize) fontSizes[style.fontSize] = (fontSizes[style.fontSize] || 0) + 1;
    const radius = style.borderTopLeftRadius;
    if (radius && radius !== "0px") radii[radius] = (radii[radius] || 0) + 1;
  }
  const ranked = (object, limit) => Object.entries(object)
    .sort((a, b) => b[1] - a[1])
    .slice(0, limit)
    .map(([value, uses]) => ({ value, uses }));

  const mediaQueries = new Set();
  const fontFaces = new Set();
  for (const sheet of Array.prototype.slice.call(document.styleSheets, 0, 12)) {
    let rules;
    try { rules = sheet.cssRules; } catch (e) { continue; }
    if (!rules) continue;
    for (const rule of Array.prototype.slice.call(rules, 0, 400)) {
      if (rule.type === 4 && rule.conditionText) mediaQueries.add(rule.conditionText);
      if (rule.type === 5 && rule.style && rule.style.fontFamily) fontFaces.add(rule.style.fontFamily);
    }
  }

  const backgroundImages = new Set();
  for (const el of examined.slice(0, 400)) {
    const value = safe(() => getComputedStyle(el).backgroundImage, "");
    if (value && value !== "none") {
      for (const match of String(value).matchAll(/url\(["']?([^"')]+)["']?\)/g)) backgroundImages.add(match[1]);
    }
  }

  const interactive = {
    buttons: safe(() => document.querySelectorAll("button, [role=button], input[type=submit]").length, 0),
    inputs: safe(() => document.querySelectorAll("input").length, 0),
    selects: safe(() => document.querySelectorAll("select").length, 0),
    textareas: safe(() => document.querySelectorAll("textarea").length, 0),
    details: safe(() => document.querySelectorAll("details").length, 0),
    aria_expanded: safe(() => document.querySelectorAll("[aria-expanded]").length, 0),
    aria_controls: safe(() => document.querySelectorAll("[aria-controls]").length, 0),
    contenteditable: safe(() => document.querySelectorAll("[contenteditable=true]").length, 0),
    hash_anchors: safe(() => document.querySelectorAll('a[href^="#"]').length, 0),
    dialog_like: safe(() => document.querySelectorAll("dialog, [role=dialog], [aria-modal=true]").length, 0),
  };

  const effectHint = (el) => {
    const token = `${el.tagName} ${attr(el, "class")} ${attr(el, "aria-expanded")} ${text(el, 40)}`.toLowerCase();
    if (attr(el, "aria-expanded") || el.tagName === "SUMMARY" || el.tagName === "DETAILS") return "expand";
    if (/close|toggle|menu|filter|sort|search/.test(token)) return "toggle_or_filter";
    if (/submit|send|save|subscribe|sign|log|search/.test(token)) return "submit";
    if (/next|prev|more|load/.test(token)) return "paginate";
    return "unknown";
  };

  const candidates = [];
  const candidateSelectors = [
    ["button", "button"],
    ["role=button", "[role=button]"],
    ["summary", "summary"],
    ["aria-expanded", "[aria-expanded]"],
    ["aria-controls", "[aria-controls]"],
    ["hash-link", 'a[href^="#"]:not([href="#"])'],
  ];
  for (const [kind, selector] of candidateSelectors) {
    for (const el of Array.prototype.slice.call(document.querySelectorAll(selector), 0, 5)) {
      candidates.push({
        kind,
        effect_hint: effectHint(el),
        label: text(el, 60) || labelOf(el),
        css: cssPath(el),
        visible: visible(el),
      });
    }
  }

  const elementChildren = (node) => Array.prototype.filter.call(node.children || [], el =>
    ["SCRIPT", "STYLE", "NOSCRIPT", "LINK", "TEMPLATE", "META"].indexOf(el.tagName) === -1
  );

  // Many real pages wrap everything in one layout <div>, so "direct children of
  // main/body" yields a single section spanning the whole document -- true but
  // useless. Descend through single-child wrappers (bounded) until the page's
  // actual bands appear.
  let container = safe(() => document.querySelector("main") || document.body, document.body);
  let containerChildren = safe(() => elementChildren(container), []);
  let descents = 0;
  while (containerChildren.length <= 1 && descents < 3) {
    const only = containerChildren[0];
    if (!only) break;
    const next = safe(() => elementChildren(only), []);
    if (next.length === 0) break;
    container = only;
    containerChildren = next;
    descents += 1;
  }
  const containerInfo = { css: cssPath(container), descents: descents };
  const sections = containerChildren.slice(0, LIMIT_SECTIONS).map(sectionOf);
  if (!sections.length) sections.push(sectionOf(container, 0));

  const anchors = Array.prototype.slice.call(document.querySelectorAll("a[href]"), 0);
  const origin = safe(() => location.origin, "");
  const internal = anchors.filter(anchor => safe(() => new URL(anchor.href, location.href).origin === origin, false));
  const externalHosts = Array.from(new Set(anchors.map(anchor => safe(() => {
    const url = new URL(anchor.href, location.href);
    return url.origin === origin ? "" : url.host;
  }, "")).filter(Boolean))).slice(0, 12);

  const navs = Array.prototype.slice.call(document.querySelectorAll("nav, header, footer"), 0).slice(0, 8).map(nav => ({
    css: cssPath(nav),
    region: nav.tagName.toLowerCase(),
    links: Array.prototype.slice.call(nav.querySelectorAll("a[href]"), 0, 30).map(linkOf),
  }));

  return {
    page: {
      url: safe(() => location.href, ""),
      origin: origin,
      title: safe(() => document.title || "", ""),
      lang: safe(() => document.documentElement.lang || "", ""),
      meta_description: safe(() => {
        const meta = document.querySelector('meta[name="description"]');
        return meta ? norm(meta.getAttribute("content")) : "";
      }, ""),
      canonical: safe(() => {
        const link = document.querySelector('link[rel="canonical"]');
        return link ? (link.href || norm(link.getAttribute("href"))) : "";
      }, ""),
      charset: safe(() => document.characterSet || "", ""),
      viewport_meta: safe(() => {
        const meta = document.querySelector('meta[name="viewport"]');
        return meta ? norm(meta.getAttribute("content")) : "";
      }, ""),
      viewport: { width: window.innerWidth, height: window.innerHeight },
      scroll: {
        width: document.documentElement.scrollWidth,
        height: document.documentElement.scrollHeight,
        client_width: document.documentElement.clientWidth,
      },
    },
    dom: {
      element_count: safe(() => document.getElementsByTagName("*").length, 0),
      script_count: safe(() => document.scripts.length, 0),
      noscript_text: safe(() => {
        const noscript = document.querySelector("noscript");
        return noscript ? text(noscript, 160) : "";
      }, ""),
      body_text_length: safe(() => (document.body ? (document.body.innerText || "").replace(/\s+/g, " ").trim().length : 0), 0),
      main_present: safe(() => document.querySelectorAll("main").length > 0, false),
      mount_point: safe(() => {
        const mount = document.querySelector("#root, #app, #__next, #___gatsby, [data-reactroot]");
        if (!mount) return "";
        const empty = (mount.children.length === 0) && (mount.innerText || "").trim().length === 0;
        return empty ? cssPath(mount) : "";
      }, ""),
    },
    landmarks: {
      counts: {
        header: safe(() => document.querySelectorAll("header").length, 0),
        nav: safe(() => document.querySelectorAll("nav").length, 0),
        main: safe(() => document.querySelectorAll("main").length, 0),
        footer: safe(() => document.querySelectorAll("footer").length, 0),
        aside: safe(() => document.querySelectorAll("aside").length, 0),
        section: safe(() => document.querySelectorAll("section").length, 0),
        article: safe(() => document.querySelectorAll("article").length, 0),
        form: safe(() => document.querySelectorAll("form").length, 0),
      },
      regions: navs.map(nav => ({ tag: nav.region, css: nav.css, link_count: nav.links.length })),
    },
    headings: safe(() => Array.prototype.slice.call(document.querySelectorAll("h1, h2, h3, h4, h5, h6"), 0, LIMIT_HEADINGS).map(heading => ({
      level: Number(heading.tagName.substring(1)),
      text: text(heading, 120),
      css: cssPath(heading),
      in_nav: safe(() => !!heading.closest("nav, header, footer"), false),
    })), []),
    sections: sections,
    section_container: containerInfo,
    navs: navs,
    forms: safe(() => Array.prototype.slice.call(document.forms, 0, 6).map(formOf), []),
    tables: safe(() => Array.prototype.slice.call(document.querySelectorAll("table"), 0, 6).map(tableOf), []),
    lists: safe(() => Array.prototype.slice.call(document.querySelectorAll("ul, ol"), 0, 10).map(listOf), []),
    links: {
      total: anchors.length,
      internal: internal.length,
      external_hosts: externalHosts,
      samples: anchors.slice(0, LIMIT_LINKS).map(linkOf),
    },
    assets: {
      image_count: safe(() => document.querySelectorAll("img").length, 0),
      images: safe(() => Array.prototype.slice.call(document.querySelectorAll("img"), 0, LIMIT_SAMPLES).map(imageOf), []),
      images_without_alt: safe(() => Array.prototype.filter.call(document.querySelectorAll("img"), image => !image.hasAttribute("alt")).length, 0),
      stylesheets: safe(() => Array.prototype.slice.call(document.querySelectorAll('link[rel~="stylesheet"][href]'), 0, 10).map(link => link.href), []),
      icons: safe(() => Array.prototype.slice.call(document.querySelectorAll('link[rel~="icon"], link[rel="apple-touch-icon"]'), 0, 6).map(link => ({
        href: link.href,
        rel: link.getAttribute("rel") || "",
        sizes: link.getAttribute("sizes") || "",
      })), []),
      background_images: Array.from(backgroundImages).slice(0, 8),
      font_faces: Array.from(fontFaces).slice(0, 10),
      svg_count: safe(() => document.querySelectorAll("svg").length, 0),
    },
    styles: {
      palette: ranked(palette, 12),
      typography: ranked(fonts, 8),
      font_sizes: ranked(fontSizes, 10),
      radii: ranked(radii, 8),
      media_queries: Array.from(mediaQueries).slice(0, 20),
      samples: safe(() => {
        const result = {};
        const selectors = {
          body: "body", h1: "h1", h2: "h2", h3: "h3", p: "p", a: "a", button: "button",
          input: "input", header: "header", nav: "nav", main: "main", section: "section",
          footer: "footer", table: "table", th: "th", li: "li", card: "article, .card",
        };
        for (const [key, selector] of Object.entries(selectors)) {
          const el = document.querySelector(selector);
          if (!el) continue;
          result[key] = Object.assign({ css: cssPath(el), text: text(el, 60) }, styleOf(el));
        }
        return result;
      }, {}),
    },
    interactions: {
      counts: interactive,
      candidates: candidates.slice(0, 20),
    },
  };
}
"""


def extract_page(page, *, timeout_ms=None):
    """Run the payload in a live page and return the raw dict."""
    if timeout_ms:
        page.set_default_timeout(timeout_ms)
    return page.evaluate(PAGE_FACTS_JS)


def _page_evidence(url, excerpt=""):
    return evidence("page", url or "about:blank", page=url, excerpt=excerpt)


def build_page_record(
    extraction,
    *,
    requested_url,
    final_url,
    status,
    depth,
    elapsed_seconds,
    discovered_on="",
    screenshot="",
    content_type="",
    body_bytes=0,
    redirects=(),
    console_errors=(),
    failed_requests=(),
):
    """Turn raw extraction into a page record with facts and element evidence."""
    url = final_url or requested_url
    page_data = extraction.get("page", {}) or {}
    dom = extraction.get("dom", {}) or {}
    landmarks = extraction.get("landmarks", {}) or {}
    counts = landmarks.get("counts", {}) or {}
    regions = landmarks.get("regions", []) or []
    unavailable = []

    # --- identity ---------------------------------------------------------
    identity = {}
    title = (page_data.get("title") or "").strip()
    if title:
        identity["title"] = fact(title, BASIS_OBSERVED, [_page_evidence(url, title)])
    else:
        identity["title"] = fact("", BASIS_UNKNOWN, note="the document has no <title>")
        unavailable.append({"field": "identity.title", "reason": "absent", "detail": "no <title> element"})

    lang = (page_data.get("lang") or "").strip()
    if lang:
        identity["lang"] = fact(lang, BASIS_OBSERVED, [_page_evidence(url, "<html lang>")])
    else:
        identity["lang"] = fact("", BASIS_UNKNOWN, note="<html> has no lang attribute")
        unavailable.append({"field": "identity.lang", "reason": "absent", "detail": "no lang attribute"})

    description = (page_data.get("meta_description") or "").strip()
    if description:
        identity["meta_description"] = fact(
            description, BASIS_OBSERVED, [evidence("selector", 'meta[name="description"]', page=url)]
        )
    else:
        identity["meta_description"] = fact("", BASIS_UNKNOWN, note="no meta description")
        unavailable.append({"field": "identity.meta_description", "reason": "absent", "detail": "no meta description"})

    canonical = (page_data.get("canonical") or "").strip()
    if canonical:
        identity["canonical_url"] = fact(
            canonical, BASIS_OBSERVED, [evidence("selector", 'link[rel="canonical"]', page=url)]
        )
    else:
        identity["canonical_url"] = fact("", BASIS_UNKNOWN, note="no canonical link element")
        unavailable.append(
            {"field": "identity.canonical_url", "reason": "absent", "detail": 'no link[rel="canonical"]'}
        )

    identity["requested_url"] = fact(requested_url, BASIS_OBSERVED, [_page_evidence(requested_url)])
    identity["final_url"] = fact(url, BASIS_OBSERVED, [_page_evidence(url)])
    identity["status"] = fact(status, BASIS_OBSERVED, [_page_evidence(url, f"HTTP {status}")])
    identity["content_type"] = fact(
        content_type or "unknown",
        BASIS_OBSERVED if content_type else BASIS_UNKNOWN,
        [evidence("header", f"content-type: {content_type}", page=url)] if content_type else (),
        note="" if content_type else "the response declared no content type",
    )
    identity["viewport"] = fact(
        {"width": page_data.get("viewport", {}).get("width", 0),
         "height": page_data.get("viewport", {}).get("height", 0)},
        BASIS_OBSERVED,
        [evidence("computed-style", "window.innerWidth/innerHeight", page=url)],
    )

    # --- structure --------------------------------------------------------
    structure = {}
    region_evidence = [
        evidence("selector", region.get("css", ""), page=url)
        for region in regions
        if region.get("css")
    ][:4]
    if counts:
        structure["landmarks"] = fact(
            counts,
            BASIS_OBSERVED,
            region_evidence or [_page_evidence(url, "no landmark elements present")],
            note="" if region_evidence else "the page declares no header/nav/main/footer elements",
        )
    if not counts.get("main"):
        unavailable.append(
            {
                "field": "structure.landmarks.main",
                "reason": "absent",
                "detail": "no <main> element; sections were taken from the direct children of <body>",
            }
        )

    headings = extraction.get("headings", []) or []
    structure["heading_outline"] = {
        "count": len(headings),
        "sampled": len(headings) < 40,
        "sample_cap": 40,
        "h1_count": sum(1 for heading in headings if heading.get("level") == 1),
        "levels": [heading.get("level") for heading in headings],
        "items": headings[:12],
        "evidence": [
            evidence("selector", heading.get("css", ""), page=url, excerpt=heading.get("text", ""))
            for heading in headings[:6]
            if heading.get("css")
        ],
    }
    if any(heading.get("level") == 1 for heading in headings) and (
        sum(1 for heading in headings if heading.get("level") == 1) > 1
    ):
        structure["heading_anomaly"] = fact(
            "multiple h1 elements on one document",
            BASIS_OBSERVED,
            [
                evidence("selector", heading.get("css", ""), page=url, excerpt=heading.get("text", ""))
                for heading in headings
                if heading.get("level") == 1
            ][:4],
            note="worth surfacing: heading order is not a reliable single-title signal on this page",
        )

    sections = []
    section_items = extraction.get("sections", []) or []
    for item in section_items:
        role = item.get("role_hint") or "content"
        sections.append(
            {
                "index": item.get("index", 0),
                "tag": item.get("tag", ""),
                "css": item.get("css", ""),
                "heading": item.get("heading", ""),
                "text_length": item.get("text_length", 0),
                "link_count": item.get("link_count", 0),
                "child_kinds": item.get("child_kinds", []),
                "has_form": item.get("has_form", False),
                "has_table": item.get("has_table", False),
                "has_image": item.get("has_image", False),
                "visible": item.get("visible", True),
                "role": fact(
                    role,
                    BASIS_INFERRED,
                    confidence=0.5,
                    evidence=[evidence("selector", item.get("css", ""), page=url)],
                    note="class/id/tag heuristic; not a semantic observation",
                ),
            }
        )
    structure["sections"] = sections
    container = extraction.get("section_container") or {}
    if container.get("css"):
        structure["section_container"] = fact(
            {"css": container.get("css"), "wrapper_descents": container.get("descents", 0)},
            BASIS_OBSERVED,
            [evidence("selector", container.get("css", ""), page=url)],
            note="the element whose direct children were treated as page sections"
            + (
                "; single-child wrappers were descended to reach real bands"
                if container.get("descents")
                else ""
            ),
        )
    structure["nav_regions"] = extraction.get("navs", []) or []

    body_text_length = int(dom.get("body_text_length") or 0)
    mount_point = dom.get("mount_point") or ""
    structure["dom"] = {
        "element_count": dom.get("element_count", 0),
        "script_count": dom.get("script_count", 0),
        "body_text_length": body_text_length,
        "main_present": dom.get("main_present", False),
        "mount_point": mount_point,
        "noscript_text": dom.get("noscript_text", ""),
        "evidence": [_page_evidence(url, f"{body_text_length} characters of rendered body text")],
    }
    if body_text_length < 200 and mount_point:
        structure["rendering"] = fact(
            "js_shell",
            BASIS_INFERRED,
            confidence=0.7,
            evidence=[evidence("selector", mount_point, page=url)],
            note="almost no rendered text and an empty mount element: the app renders after load",
        )
        unavailable.append(
            {
                "field": "structure.sections",
                "reason": "js_only",
                "detail": "the document is an empty mount point; content is rendered by JavaScript",
            }
        )
    else:
        structure["rendering"] = fact(
            "server_rendered",
            BASIS_INFERRED,
            confidence=0.6,
            evidence=[_page_evidence(url, f"{body_text_length} characters of rendered body text")],
            note="classification from rendered text volume only",
        )

    # --- forms ------------------------------------------------------------
    forms = []
    for form in extraction.get("forms", []) or []:
        controls = form.get("controls", []) or []
        forms.append(
            {
                "index": form.get("index", 0),
                "css": form.get("css", ""),
                "id": form.get("id", ""),
                "name": form.get("name", ""),
                "action": form.get("action", ""),
                "action_raw": form.get("action_raw", ""),
                "method": form.get("method", "GET"),
                "enctype": form.get("enctype", ""),
                "controls": controls,
                "control_count": len(controls),
                "required_count": sum(1 for control in controls if control.get("required")),
                "labelled_count": sum(1 for control in controls if control.get("label")),
                "submit_label": next(
                    (
                        control.get("button_label") or control.get("label")
                        for control in controls
                        if control.get("type") == "submit" or control.get("tag") == "button"
                    ),
                    "",
                ),
                "evidence": [
                    evidence("form", form.get("css", ""), page=url, excerpt=form.get("action", ""))
                ],
            }
        )

    controls = extraction.get("interactions", {}).get("counts", {}) or {}
    tables = extraction.get("tables", []) or []
    for table in tables:
        table["evidence"] = [evidence("selector", table.get("css", ""), page=url)]
    lists = extraction.get("lists", []) or []
    for item in lists:
        item["evidence"] = [evidence("selector", item.get("css", ""), page=url)]

    # --- interaction census ----------------------------------------------
    interactions = {
        "counts": controls,
        "candidates": [],
        "note": "controls are counted, not exercised: Phase 2 never clicks, submits or navigates",
    }
    for candidate in extraction.get("interactions", {}).get("candidates", []) or []:
        interactions["candidates"].append(
            {
                "kind": candidate.get("kind", ""),
                "label": candidate.get("label", ""),
                "css": candidate.get("css", ""),
                "visible": candidate.get("visible", False),
                "effect": fact(
                    candidate.get("effect_hint") or "unknown",
                    BASIS_INFERRED,
                    confidence=0.4,
                    evidence=[evidence("selector", candidate.get("css", ""), page=url,
                                       excerpt=candidate.get("label", ""))],
                    note="inferred from label/attributes; the control was not activated",
                ),
            }
        )

    # --- assets -----------------------------------------------------------
    raw_assets = extraction.get("assets", {}) or {}
    images = []
    for image in raw_assets.get("images", []) or []:
        images.append(
            {
                "src": image.get("src", ""),
                "alt": image.get("alt", ""),
                "alt_present": "alt" in image and image.get("alt") is not None,
                "natural": [image.get("natural_width", 0), image.get("natural_height", 0)],
                "loading": image.get("loading", ""),
                "srcset": image.get("srcset", ""),
                "css": image.get("css", ""),
                "visible": image.get("visible", False),
                "evidence": [evidence("asset", image.get("src", "") or image.get("css", ""), page=url)],
            }
        )
    assets = {
        "image_count": raw_assets.get("image_count", 0),
        "images": images,
        "images_without_alt": raw_assets.get("images_without_alt", 0),
        "stylesheets": raw_assets.get("stylesheets", []) or [],
        "icons": raw_assets.get("icons", []) or [],
        "background_images": raw_assets.get("background_images", []) or [],
        "font_faces": raw_assets.get("font_faces", []) or [],
        "svg_count": raw_assets.get("svg_count", 0),
        "mirrored": False,
        "note": "references only: Phase 2 discovers assets and never downloads them",
    }
    if assets["stylesheets"]:
        assets["stylesheet_evidence"] = [
            evidence("asset", href, page=url) for href in assets["stylesheets"][:4]
        ]

    # --- styles -----------------------------------------------------------
    raw_styles = extraction.get("styles", {}) or {}
    styles = {
        "palette": raw_styles.get("palette", []) or [],
        "typography": raw_styles.get("typography", []) or [],
        "font_sizes": raw_styles.get("font_sizes", []) or [],
        "radii": raw_styles.get("radii", []) or [],
        "media_queries": raw_styles.get("media_queries", []) or [],
        "samples": raw_styles.get("samples", {}) or {},
    }
    if styles["palette"]:
        styles["palette_fact"] = fact(
            [item["value"] for item in styles["palette"][:6]],
            BASIS_OBSERVED,
            [
                evidence(
                    "computed-style",
                    f"color/background-color used {item['uses']} times: {item['value']}",
                    page=url,
                )
                for item in styles["palette"][:4]
            ],
        )
    if styles["typography"]:
        styles["typography_fact"] = fact(
            [item["value"] for item in styles["typography"][:4]],
            BASIS_OBSERVED,
            [
                evidence("computed-style", f"font-family used {item['uses']} times: {item['value']}", page=url)
                for item in styles["typography"][:3]
            ],
        )
    if not styles["media_queries"]:
        unavailable.append(
            {
                "field": "styles.media_queries",
                "reason": "inaccessible",
                "detail": "no same-origin stylesheet rules are readable (CSSOM may be blocked)",
            }
        )

    # --- links ------------------------------------------------------------
    raw_links = extraction.get("links", {}) or {}
    links = {
        "total": raw_links.get("total", 0),
        "internal": raw_links.get("internal", 0),
        "external_hosts": raw_links.get("external_hosts", []) or [],
        "samples": raw_links.get("samples", []) or [],
        "evidence": [
            evidence("link", sample.get("href", "") or sample.get("css", ""), page=url)
            for sample in (raw_links.get("samples", []) or [])[:5]
            if sample.get("href") or sample.get("css")
        ],
    }

    return PageRecord(
        requested_url=requested_url,
        url=url,
        status=status,
        depth=depth,
        discovered_on=discovered_on,
        elapsed_seconds=round(elapsed_seconds, 2),
        identity=identity,
        structure=structure,
        forms=forms,
        controls=controls,
        tables=tables,
        lists=lists,
        assets=assets,
        styles=styles,
        interactions=interactions,
        links=links,
        screenshot=screenshot,
        content_type=content_type,
        body_bytes=body_bytes,
        redirects=list(redirects),
        console_errors=list(console_errors),
        failed_requests=list(failed_requests),
        unavailable=unavailable,
    )


def internal_links(record):
    """Same-origin links this page offered, as ``(href, text, rel)``."""
    from urllib.parse import urljoin

    found = []
    seen = set()
    for sample in record.links.get("samples", []) or []:
        href = (sample.get("href") or "").strip()
        if not href or href.lower().startswith(("javascript:", "mailto:", "tel:", "data:")):
            continue
        absolute = urljoin(record.url, href)
        if absolute in seen:
            continue
        seen.add(absolute)
        found.append({"url": absolute, "text": sample.get("text", ""), "rel": sample.get("rel", "")})
    return found


def dump(extraction):
    return json.dumps(extraction, indent=2, ensure_ascii=False)
