"""A deterministic, route-driven React application rendered from a WebsitePlan.

This is the Phase 5 replacement for "one tab per resource" when the plan describes a
*website*: the declared routes are the application's routes, each page is its own
component, and the shared header, navigation and footer come from the plan's
navigation. Nothing here asks a model for code, so the generated application is a
pure function of the plan and can be re-generated identically.

Design decisions that matter:

* **Hash routes.** A route is rendered at ``#/guides/``, not ``/guides/``. The
  generated app must work from any static host (and from ``vite preview``) without a
  server rewrite rule, and the browser test drives it through the real address bar.
  The declared route is never altered: ``#`` + ``/guides/`` is exactly the observed
  route, and every page element carries ``data-route`` with the plan's value.
* **One component per declared page.** Pages are not tabs and not CRUD screens; each
  declared page gets its own file, so a page's sections are page-specific code while
  the layout stays shared.
* **No invented destinations.** A resolved navigation item links to its declared
  route. An unresolved one is rendered as a ``<span aria-disabled>`` -- never an
  anchor with a guessed href. An external item keeps the URL that was observed and
  opens in a new tab, so the app never depends on the source site to function.
* **No invented data.** A form is rendered with the controls that were observed and
  says its submission behaviour was not; a table/list surface from the page is
  described as observed content, not turned into a CRUD screen; an image is an alt
  text placeholder that records the observed URL instead of hot-linking the source.
"""

import json
import re

from core.domain import plural_name, snake
from site_inspection.model import BASIS_INFERRED, BASIS_UNKNOWN

APP_VERSION = "website-shell/1.0"

# Placeholders substituted into the small, fixed templates below. A page id never
# needs escaping in JSX because every page component reads its data from site.js.
JSX_TEMPLATE = """import PageLayout from "../components/PageLayout.jsx";
import { pageForRoute } from "../site.js";

// Page __PAGE_ID__ of the plan. The component asks site.js for whichever page the
// current route resolves to, so it always renders the plan's own data for it.
export default function __NAME__({ route }) {
  return <PageLayout page={pageForRoute(route)} route={route} />;
}
"""

APP_TEMPLATE = """import { useEffect, useState } from "react";
import "./App.css";
import { SITE, pageForRoute } from "./site.js";
import { currentRoute } from "./router.js";
import SiteHeader from "./components/SiteHeader.jsx";
import SiteFooter from "./components/SiteFooter.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";
__IMPORTS__

// Every declared page of the website plan, by its stable plan id. The shell is
// generated, so this table and route table can never disagree with the plan.
const PAGE_COMPONENTS = {
__REGISTRY__
};

export default function App() {
  const [route, setRoute] = useState(currentRoute());

  const page = pageForRoute(route);
  const PageComponent = page ? PAGE_COMPONENTS[page.id] : NotFoundPage;

  useEffect(() => {
    function handleRouteChange() {
      setRoute(currentRoute());
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", handleRouteChange);
    return () => window.removeEventListener("hashchange", handleRouteChange);
  }, []);

  // A multi-page site has a per-page document title; the shell sets it from the
  // plan's observed title for the route that is being rendered.
  useEffect(() => {
    const current = pageForRoute(route);
    if (!current) {
      document.title = "Page not found | " + SITE.title;
    } else if (current.title && current.title !== SITE.title) {
      document.title = current.title + " | " + SITE.title;
    } else {
      document.title = SITE.title;
    }
  }, [route]);

  return (
    <div className="site" data-plan-id={SITE.planId}>
      <a
        className="skip-link"
        href="#main"
        onClick={(event) => {
          // The hash is the application's route, so the skip link moves focus
          // instead of changing the route to "main".
          event.preventDefault();
          const main = document.getElementById("main");
          if (main) {
            main.focus();
            main.scrollIntoView();
          }
        }}
      >
        Skip to content
      </a>
      <SiteHeader route={route} />
      <main className="app-main" id="main" tabIndex={-1} data-page-id={page ? page.id : "not-found"}>
        {PageComponent ? (
          <PageComponent route={route} />
        ) : (
          <NotFoundPage route={route} />
        )}
      </main>
      <SiteFooter />
    </div>
  );
}
"""

site_js_template = """// Generated from the website plan by __ADAPTER__.
// Every value here is a fact recorded by the Phase 1-3 inspection of the source
// site; nothing is authored by a model. Provenance for each value stays in
// website_plan.json next to the plan this application was generated from.
export const SITE = __SITE__;

export function pageForRoute(route) {
  const wanted = String(route || "/");
  const exact = SITE.pages.find((page) => page.route === wanted);
  if (exact) {
    return exact;
  }
  const alternate = wanted.endsWith("/") && wanted !== "/" ? wanted.slice(0, -1) : "/" + wanted;
  return SITE.pages.find((page) => page.route === alternate) || null;
}

export const HOME_ROUTE = __HOME__;
"""

ROUTER_JS = """// Hash routing: the application is a static bundle, so a declared route such as
// "/guides/" is addressed as "#/guides/". No server rewrite is required and the
// route survives a reload or a copied link.
export function currentRoute() {
  const raw = window.location.hash.replace(/^#/, "");
  if (!raw) {
    return "/";
  }
  return raw.startsWith("/") ? raw : "/" + raw;
}

export function href(route) {
  return "#" + route;
}

export function navigate(route) {
  window.location.hash = route;
}
"""

HEADER_TEMPLATE = """import { SITE } from "../site.js";
import SiteNav from "./SiteNav.jsx";
import { href } from "../router.js";

export default function SiteHeader({ route }) {
  return (
    <header className="site-header">
      <div className="site-header__inner">
        <a className="site-title" href={href(SITE.homeRoute)}>
          {SITE.title}
        </a>
        <SiteNav items={SITE.primaryNav} label="Primary" route={route} />
      </div>
    </header>
  );
}
"""

FOOTER_TEMPLATE = """import { SITE } from "../site.js";
import SiteNav from "./SiteNav.jsx";

export default function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="site-footer__inner">
        <SiteNav items={SITE.footerNav} label="Footer" route="" />
        <p className="site-footer__note">
          Reconstructed from <span className="source-url">{SITE.sourceUrl}</span> by
          deterministic generation from a website specification. Destinations that
          were not inspected are marked and are not links.
        </p>
      </div>
    </footer>
  );
}
"""

NAV_TEMPLATE = """import { href } from "../router.js";

// A navigation item is one of three things, and the difference is the point:
// an internal destination that was inspected (a link to its declared route), an
// internal destination that was *not* inspected (not a link: no destination is
// invented), or an external destination (its observed URL, never fetched).
export default function SiteNav({ items, label, route }) {
  if (!items || items.length === 0) {
    return null;
  }
  return (
    <nav className="site-nav" aria-label={label}>
      <ul className="site-nav__list">
        {items.map((item) => {
          const current = item.kind === "internal" && item.route === route;
          if (item.kind === "unresolved") {
            return (
              <li key={item.key} className="site-nav__item">
                <span
                  className="nav-link nav-link--unresolved"
                  aria-disabled="true"
                  data-unresolved={item.target}
                  title={item.reason || "Not inspected"}
                >
                  {item.label}
                </span>
              </li>
            );
          }
          if (item.kind === "external") {
            return (
              <li key={item.key} className="site-nav__item">
                <a
                  className="nav-link nav-link--external"
                  href={item.target}
                  rel="noopener noreferrer"
                  target="_blank"
                  data-external={item.target}
                >
                  {item.label}
                </a>
              </li>
            );
          }
          return (
            <li key={item.key} className="site-nav__item">
              <a
                className={current ? "nav-link nav-link--current" : "nav-link"}
                href={href(item.route)}
                data-route={item.route}
                aria-current={current ? "page" : undefined}
              >
                {item.label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
"""

PAGE_LAYOUT_TEMPLATE = """import SectionBlock from "./SectionBlock.jsx";
import ObservedAsset from "./ObservedAsset.jsx";
import ObservedForm from "./ObservedForm.jsx";

export default function PageLayout({ page, route }) {
  if (!page) {
    return null;
  }
  return (
    <article className="page" data-page-id={page.id} data-route={page.route}>
      <header className="page-header">
        <p className="page-route">
          <code>{page.route}</code> · page id <code>{page.id}</code>
        </p>
        <h1 className="page-title">{page.title || page.route}</h1>
        {page.purpose ? (
          <p className="page-purpose">
            purpose: {page.purpose} ({page.purposeBasis || "unknown"})
          </p>
        ) : null}
      </header>

      {page.sections.length === 0 ? (
        <p className="page-empty">This page declared no sections.</p>
      ) : (
        page.sections.map((section, index) => (
          <SectionBlock key={page.id + "-section-" + index} section={section} order={index} />
        ))
      )}

      {page.images.length > 0 ? (
        <section className="section section--assets" aria-label="Observed images">
          <h2 className="section-title">Images observed on this page</h2>
          <div className="asset-grid">
            {page.images.map((image) => (
              <ObservedAsset key={image.url} image={image} />
            ))}
          </div>
        </section>
      ) : null}

      {page.forms.length > 0 ? (
        <section className="section section--forms" aria-label="Observed forms">
          <h2 className="section-title">Forms observed on this page</h2>
          {page.forms.map((form, index) => (
            <ObservedForm key={page.id + "-form-" + index} form={form} />
          ))}
        </section>
      ) : null}
    </article>
  );
}
"""

SECTION_TEMPLATE = """// One section of a declared page: its order, its inferred role and its heading,
// plus the amount of body content the inspection measured. The copy itself was
// never captured (Phase 3 records structure, not text), so the block shows the
// measurement instead of inventing prose.
export default function SectionBlock({ section, order }) {
  return (
    <section
      className={"section section--" + (section.role || "content")}
      data-section-index={order}
      data-section-role={section.role || "content"}
      data-section-basis={section.roleBasis || "unknown"}
    >
      {section.heading ? (
        <h2 className="section-title">{section.heading}</h2>
      ) : (
        <h2 className="section-title section-title--role">{section.role || "content"} section</h2>
      )}
      <p className="section-measure">
        {section.textLength} character(s) of text · {section.linkCount} link(s) observed
        {section.componentId ? " · component " + section.componentId : ""}
      </p>
    </section>
  );
}
"""

ASSET_TEMPLATE = """// An image observed on the source page, rendered as an alt-text placeholder.
// The source URL is recorded, never requested: the generated application has no
// runtime dependency on the site it was reconstructed from.
export default function ObservedAsset({ image }) {
  return (
    <figure className="asset" data-asset-src={image.url}>
      <div className="asset__placeholder" role="img" aria-label={image.alt || "observed image"}>
        {image.alt || "image"}
      </div>
      <figcaption className="asset__caption">
        {image.alt ? image.alt + " · " : ""}
        <span className="source-url">{image.url}</span>
      </figcaption>
    </figure>
  );
}
"""

FORM_TEMPLATE = """import { useState } from "react";

// The form's controls are the observed ones. Submission was never exercised during
// inspection, so nothing is sent and nothing is invented: the panel says what was
// observed and stops.
export default function ObservedForm({ form }) {
  const [submitted, setSubmitted] = useState(false);

  return (
    <form
      className="observed-form"
      data-form-method={form.method}
      data-form-action={form.action}
      onSubmit={(event) => {
        event.preventDefault();
        setSubmitted(true);
      }}
    >
      {form.controls.map((control, index) => (
        <label className="field" key={form.id + "-control-" + index}>
          <span className="field__label">
            {control.label || control.name || control.type || "control"}
            {control.required ? <span className="field__required"> (required)</span> : null}
          </span>
          {control.tag === "textarea" ? (
            <textarea name={control.name} rows={3} />
          ) : control.options && control.options.length > 0 ? (
            <select name={control.name} defaultValue={control.options[0]}>
              {control.options.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          ) : (
            <input
              type={control.type === "password" ? "password" : control.type === "email" ? "email" : control.type === "number" ? "number" : "text"}
              name={control.name}
              required={control.required}
            />
          )}
        </label>
      ))}
      <button type="submit" className="button">
        {form.submitLabel || "Submit"}
      </button>
      <p className="form-note">
        {submitted
          ? "Submission behaviour was not observed during inspection, so this form does not send data."
          : "This form was observed on " + form.pageRoute + "; its submission behaviour is unknown."}
      </p>
    </form>
  );
}
"""

NOT_FOUND_TEMPLATE = """import { SITE } from "../site.js";
import { href } from "../router.js";

// An unknown route is answered by the application, not by a redirect to the source
// site: no inspected page matches, and the app says so.
export default function NotFoundPage({ route }) {
  return (
    <article className="page not-found" data-page-id="not-found" data-route="not-found">
      <header className="page-header">
        <p className="page-route">
          <code>{route}</code>
        </p>
        <h1 className="page-title">Page not found</h1>
      </header>
      <p>No inspected page of this website declares that route.</p>
      <p>
        Inspected routes: <code>{SITE.pages.map((page) => page.route).join(", ")}</code>
      </p>
      <p>
        <a className="button" href={href(SITE.homeRoute)}>
          Go to {SITE.homeRoute}
        </a>
      </p>
    </article>
  );
}
"""


def _text(fact):
    """The value of a ``{value, basis}`` fact, or the fact itself when plain."""
    if isinstance(fact, dict):
        return str(fact.get("value", "") or "")
    return str(fact or "")


def _heading_text(heading):
    """``h1: Guides`` -> ``Guides``; the level is structure, not part of the title."""
    text = str(heading or "").strip()
    match = re.match(r"^h([1-6])\s*:\s*(.+)$", text)
    return match.group(2) if match else text


def component_name(page_id):
    """A stable, valid React component name for a plan page id."""
    parts = [part for part in re.split(r"[^A-Za-z0-9]+", str(page_id)) if part]
    name = "".join(part[:1].upper() + part[1:] for part in parts) or "Page"
    if name[0].isdigit():
        name = "Page" + name
    return name if name.startswith("Page") else "Page" + name


def page_file(page_id):
    """Where a page's component lives."""
    return f"frontend/src/pages/{component_name(page_id)}.jsx"


def _kind(item):
    if item.get("resolved"):
        return "internal"
    if item.get("route"):
        return "unresolved"
    return "external"


def nav_items(plan, menu):
    """Navigation items plus the external destinations, tagged with their kind."""
    navigation = plan.get("navigation") or {}
    items = list(navigation.get(menu) or [])
    if menu == "footer":
        # External destinations are observed links out of the site: they belong in
        # the footer, not in the header menu the source used for its own pages.
        items += list(navigation.get("external") or [])
    seen, out = set(), []
    for item in items:
        target = str(item.get("target", ""))
        key = f"{menu}:{item.get('label', '')}:{target}"
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "key": key,
                "label": item.get("label", "") or target,
                "target": target,
                "route": str(item.get("route", "") or "") if item.get("resolved") or item.get("route") else "",
                "pageId": item.get("page_id", "") if item.get("resolved") else "",
                "kind": _kind(item),
                "reason": item.get("reason", ""),
            }
        )
    return out


def _images_for_page(plan, page):
    """Images observed on one page, preferring the plan's enriched asset entries.

    The plan keeps two views of the same observation: the per-page list is a list
    of URLs, the top-level ``assets.images`` carries alt text and provenance. The
    UI wants the richer one, keyed by the page that observed it.
    """
    page_id = page.get("id", "")
    images, seen = [], set()
    for image in ((plan.get("assets") or {}).get("images") or []):
        if not isinstance(image, dict) or not image.get("url"):
            continue
        if page_id not in (image.get("source_pages") or []):
            continue
        if image["url"] in seen:
            continue
        seen.add(image["url"])
        images.append({"url": image["url"], "alt": image.get("alt", "")})
    for url in ((page.get("assets") or {}).get("images") or []):
        if isinstance(url, str) and url and url not in seen:
            seen.add(url)
            images.append({"url": url, "alt": ""})
    return images


def site_payload(plan):
    """The site data module's payload: plan facts only, reshaped for the UI."""
    project = plan.get("project") or {}
    pages = []
    for page in plan.get("pages") or []:
        purpose = page.get("purpose") or {}
        pages.append(
            {
                "id": page.get("id", ""),
                "route": page.get("route", ""),
                "url": page.get("url", ""),
                "title": _text(page.get("title")),
                "purpose": _text(purpose) if _text(purpose) != "unknown" else "",
                "purposeBasis": purpose.get("basis", BASIS_UNKNOWN) if isinstance(purpose, dict) else BASIS_UNKNOWN,
                "layout": _text(page.get("layout")),
                "parentId": page.get("parent_id", "") or "",
                "sections": [
                    {
                        "order": int(section.get("order", index)),
                        "role": _text(section.get("role")),
                        "roleBasis": (section.get("role") or {}).get("basis", BASIS_INFERRED)
                        if isinstance(section.get("role"), dict)
                        else BASIS_UNKNOWN,
                        "heading": _heading_text(section.get("heading")),
                        "componentId": section.get("component_id", ""),
                        "textLength": int(section.get("text_length") or 0),
                        "linkCount": int(section.get("link_count") or 0),
                    }
                    for index, section in enumerate(page.get("sections") or [])
                ],
                "images": _images_for_page(plan, page),
                "forms": [
                    {
                        "id": form.get("id", f"{page.get('id', 'page')}-form-{index}"),
                        "method": str(form.get("method") or "GET").upper(),
                        "action": form.get("action", ""),
                        "submitLabel": form.get("submit_label", ""),
                        "pageRoute": page.get("route", ""),
                        "controls": [
                            {
                                "tag": control.get("tag", "input"),
                                "type": control.get("type", "text"),
                                "name": control.get("name", ""),
                                "label": control.get("label", ""),
                                "required": bool(control.get("required")),
                                "options": list(control.get("options") or []),
                            }
                            for control in form.get("controls") or []
                        ],
                    }
                    for index, form in enumerate(page.get("forms") or [])
                ],
                "components": list(page.get("components") or []),
            }
        )

    capabilities = plan.get("capabilities") or {}
    resources = plan.get("resources") or []
    return {
        "adapter": APP_VERSION,
        "planVersion": plan.get("plan_version", ""),
        "planId": (plan.get("source") or {}).get("plan_id", ""),
        "reconstructionId": (plan.get("source") or {}).get("reconstruction_id", ""),
        "projectName": project.get("name", "Reconstructed Website"),
        "projectType": project.get("project_type", "frontend_only"),
        "title": _text(project.get("title")) or project.get("name", ""),
        "sourceUrl": (plan.get("source") or {}).get("url", ""),
        "language": _text(project.get("language")) or "en",
        "homeRoute": _home_route(plan),
        "pageCount": len(pages),
        "resourceCount": len(resources),
        "resources": [
            {
                "name": resource.get("name", ""),
                "apiPath": resource.get("api_path", ""),
                "fields": [field.get("name", "") for field in resource.get("fields") or []],
            }
            for resource in resources
        ],
        "capabilities": {
            "requiresPageRouter": bool(capabilities.get("requires_page_router")),
            "pageCount": capabilities.get("page_count", len(pages)),
            "resourceCount": capabilities.get("resource_count", len(resources)),
        },
        "pages": pages,
        "primaryNav": nav_items(plan, "primary"),
        "footerNav": nav_items(plan, "footer"),
        "unresolved": [
            {"label": item.get("label", ""), "target": item.get("target", ""), "reason": item.get("reason", "")}
            for item in (plan.get("navigation") or {}).get("unresolved") or []
        ],
    }


def _home_route(plan):
    """The declared "/" page when there is one, else the shallowest route."""
    pages = [page for page in plan.get("pages") or [] if page.get("route")]
    for page in pages:
        if page.get("route") == "/":
            return "/"
    if not pages:
        return "/"
    return min(pages, key=lambda page: (page.get("depth") or 0, page.get("route"))).get("route", "/")


def app_source(plan):
    """``frontend/src/App.jsx``: the shell that renders a page per declared route."""
    pages = [page for page in plan.get("pages") or [] if page.get("id")]
    names = {}
    for page in pages:
        names[page["id"]] = component_name(page["id"])
    imports = "\n".join(
        f'import {names[page["id"]]} from "./pages/{names[page["id"]]}.jsx";' for page in pages
    )
    registry = "\n".join(f'  "{page["id"]}": {names[page["id"]]},' for page in pages)
    return APP_TEMPLATE.replace("__IMPORTS__", imports).replace("__REGISTRY__", registry)


def page_source(page):
    return (
        JSX_TEMPLATE.replace("__NAME__", component_name(page["id"]))
        .replace("__PAGE_ID__", page["id"])
    )


def site_source(plan):
    payload = site_payload(plan)
    return site_js_template.replace("__ADAPTER__", APP_VERSION).replace(
        "__SITE__", json.dumps(payload, indent=2, ensure_ascii=False)
    ).replace("__HOME__", json.dumps(payload["homeRoute"], ensure_ascii=False))


def _css_value(value, fallback):
    text = str(value or "").strip()
    return text if text else fallback


def parse_colour(value):
    """``#rgb``, ``#rrggbb``, ``rgb()`` and ``rgba()`` -> ``(r, g, b, a)``; else None.

    The observed palette is measured computed style, so it arrives in either hex
    or ``rgb()`` form. Anything else (``transparent``, a variable, an empty value)
    is not a colour this generator will put in a stylesheet.
    """
    text = str(value or "").strip().lower()
    match = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", text)
    if match:
        digits = match.group(1)
        if len(digits) == 3:
            digits = "".join(character * 2 for character in digits)
        return (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16), 1.0)
    match = re.fullmatch(r"rgba?\(([^)]+)\)", text)
    if match:
        parts = [part.strip() for part in match.group(1).replace("/", " ").split(",")]
        if len(parts) >= 4:
            parts = parts[:3] + [parts[3].split()[0]]
        if len(parts) == 3:
            parts.append("1")
        if len(parts) == 4:
            try:
                channels = [int(float(part)) for part in parts[:3]]
                alpha = float(parts[3])
            except ValueError:
                return None
            if all(0 <= channel <= 255 for channel in channels) and 0.0 <= alpha <= 1.0:
                return (channels[0], channels[1], channels[2], alpha)
    return None


def _hex(colour):
    return "#{:02x}{:02x}{:02x}".format(*colour[:3])


def _rgba(colour, alpha):
    return "rgba({}, {}, {}, {})".format(colour[0], colour[1], colour[2], alpha)


def _luminance(colour):
    channels = []
    for channel in colour[:3]:
        value = channel / 255
        channels.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(first, second):
    """WCAG contrast of two parsed colours; 1.0 when either is unparseable."""
    if not first or not second:
        return 1.0
    light, dark = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def readable_colour(value, surface, fallback, minimum=4.0):
    """Use an observed colour only when it can actually be read on the surface.

    A reconstruction sees the source site's *measured* colours, and one of them is
    often white text on a hero background. Taking that as the site's text colour
    produced a white-on-white page (mozilla.org, whose second most used colour is
    ``#ffffff``). The observation is kept when it passes contrast and replaced by a
    derived fallback when it does not, so the generated page stays legible without
    inventing a palette.
    """
    parsed = parse_colour(value)
    if parsed and contrast_ratio(parsed, surface) >= minimum:
        return parsed
    return fallback


def _mix(text, surface, weight):
    """A deterministic grey between two colours, used when observation fails."""
    return tuple(
        round(text[index] * weight + surface[index] * (1 - weight)) for index in range(3)
    ) + (1.0,)


def app_css(plan):
    """Styles from the observed design tokens, with a readable default fallback."""
    tokens = ((plan.get("design") or {}).get("tokens")) or {}
    roles = tokens.get("palette_roles") or {}
    raw = [entry for entry in tokens.get("palette_raw") or [] if isinstance(entry, dict)]
    raw.sort(key=lambda entry: -(entry.get("uses") or 0))
    text_colour = _text((roles.get("text_primary") or {}).get("value")) if isinstance(roles.get("text_primary"), dict) else ""
    surface = _text((roles.get("surface") or {}).get("value")) if isinstance(roles.get("surface"), dict) else ""
    accent = _text((roles.get("accent") or {}).get("value")) if isinstance(roles.get("accent"), dict) else ""
    if not accent and raw:
        accent = _text(raw[0].get("value"))
    muted = _text(raw[1].get("value")) if len(raw) > 1 else ""
    fonts = tokens.get("font_stacks") or []
    font = ""
    if fonts and isinstance(fonts[0], dict):
        font = _text(fonts[0].get("value"))
    elif fonts and isinstance(fonts[0], str):
        font = fonts[0]
    radii = tokens.get("radii") or []
    radius = ""
    if radii and isinstance(radii[0], dict):
        radius = _text(radii[0].get("value"))
    elif radii and isinstance(radii[0], str):
        radius = radii[0]

    default_text = (31, 41, 51, 1.0)
    default_surface = (255, 255, 255, 1.0)
    default_accent = (55, 118, 171, 1.0)

    surface_colour = parse_colour(surface) or default_surface
    best_text = (
        (255, 255, 255, 1.0)
        if contrast_ratio((255, 255, 255, 1.0), surface_colour) >= contrast_ratio((0, 0, 0, 1.0), surface_colour)
        else (0, 0, 0, 1.0)
    )
    text_colour = readable_colour(text_colour, surface_colour, best_text, minimum=4.5)
    accent_colour = parse_colour(accent)
    if not accent_colour or contrast_ratio(accent_colour, surface_colour) < 2.5:
        accent_colour = default_accent if contrast_ratio(default_accent, surface_colour) >= 2.5 else text_colour
    # Secondary text is a UI role, not a site colour: take an observed *neutral*
    # that is readable and distinguishable from the body colour, and derive one
    # otherwise. A brand blue is a link colour, not a muted caption colour.
    muted_colour = None
    for raw_entry in raw:
        candidate = parse_colour(_text(raw_entry.get("value")))
        if not candidate:
            continue
        if max(candidate[:3]) - min(candidate[:3]) > 24:
            continue
        if 3.0 <= contrast_ratio(candidate, surface_colour) and 1.35 <= contrast_ratio(candidate, text_colour) <= 16:
            muted_colour = candidate
            break
    if muted_colour is None:
        muted_colour = _mix(text_colour, surface_colour, 0.6)

    font = _css_value(font, '"Segoe UI", system-ui, -apple-system, sans-serif')
    radius = _css_value(radius, "6px")

    return f""":root {{
  --color-text: {_hex(text_colour)};
  --color-surface: {_hex(surface_colour)};
  --color-accent: {_hex(accent_colour)};
  --color-muted: {_hex(muted_colour)};
  --color-border: {_rgba(muted_colour, 0.25)};
  --font-body: {font};
  --radius: {radius};
  --measure: 68rem;
}}

* {{
  box-sizing: border-box;
}}

body {{
  margin: 0;
  background: var(--color-surface);
  color: var(--color-text);
  font-family: var(--font-body);
  line-height: 1.55;
}}

a {{
  color: var(--color-accent);
}}

.site {{
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}}

.skip-link {{
  position: absolute;
  left: -999px;
}}

.skip-link:focus {{
  left: 1rem;
  top: 1rem;
  background: var(--color-surface);
  padding: 0.5rem;
}}

.site-header {{
  border-bottom: 1px solid var(--color-border);
  background: var(--color-surface);
}}

.site-header__inner,
.site-footer__inner {{
  max-width: var(--measure);
  margin: 0 auto;
  padding: 1rem 1.25rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1rem;
}}

.site-title {{
  font-size: 1.15rem;
  font-weight: 600;
  text-decoration: none;
  color: var(--color-text);
}}

.site-nav__list {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1rem;
  list-style: none;
  margin: 0;
  padding: 0;
}}

.nav-link {{
  text-decoration: none;
  color: var(--color-muted);
}}

.nav-link--current {{
  color: var(--color-accent);
  font-weight: 600;
  box-shadow: inset 0 -2px 0 0 var(--color-accent);
}}

.nav-link--unresolved {{
  color: var(--color-muted);
  opacity: 0.6;
  cursor: not-allowed;
  text-decoration: line-through dotted;
}}

.app-main {{
  flex: 1;
  width: 100%;
  max-width: var(--measure);
  margin: 0 auto;
  padding: 2rem 1.25rem 3rem;
}}

.page-header {{
  border-bottom: 1px solid var(--color-border);
  padding-bottom: 1rem;
  margin-bottom: 1.5rem;
}}

.page-route,
.page-purpose,
.page-empty,
.section-measure,
.form-note,
.site-footer__note {{
  color: var(--color-muted);
  font-size: 0.85rem;
  margin: 0.25rem 0;
}}

.page-title {{
  margin: 0.25rem 0;
  font-size: clamp(1.6rem, 2.4vw, 2.35rem);
  line-height: 1.2;
}}

.section {{
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  padding: 1rem 1.25rem;
  margin-bottom: 1rem;
  background: color-mix(in srgb, var(--color-surface) 88%, var(--color-accent) 4%);
}}

.section--hero {{
  border-left: 4px solid var(--color-accent);
  padding: 1.75rem 1.25rem;
}}

.section-title {{
  margin: 0 0 0.5rem;
  font-size: 1.15rem;
}}

.section-title--role {{
  text-transform: capitalize;
  color: var(--color-muted);
  font-weight: 600;
  font-size: 0.95rem;
  letter-spacing: 0.02em;
}}

.asset-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr));
  gap: 1rem;
}}

.asset {{
  margin: 0;
}}

.asset__placeholder {{
  display: grid;
  place-items: center;
  min-height: 6rem;
  border: 1px dashed var(--color-border);
  border-radius: var(--radius);
  background: repeating-linear-gradient(45deg, transparent, transparent 8px, var(--color-border) 8px, var(--color-border) 9px);
  color: var(--color-muted);
  font-size: 0.85rem;
  padding: 0.5rem;
  text-align: center;
}}

.asset__caption {{
  font-size: 0.75rem;
  color: var(--color-muted);
  margin-top: 0.35rem;
  overflow-wrap: anywhere;
}}

.source-url {{
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.75rem;
  overflow-wrap: anywhere;
}}

.observed-form {{
  display: grid;
  gap: 0.75rem;
  max-width: 32rem;
}}

.field {{
  display: grid;
  gap: 0.25rem;
}}

.field__label {{
  font-size: 0.85rem;
  color: var(--color-muted);
}}

.field input,
.field select,
.field textarea {{
  font: inherit;
  padding: 0.45rem 0.55rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  background: var(--color-surface);
  color: var(--color-text);
}}

.button {{
  display: inline-block;
  justify-self: start;
  padding: 0.5rem 1rem;
  border: 1px solid var(--color-accent);
  border-radius: var(--radius);
  background: var(--color-accent);
  color: var(--color-surface);
  font: inherit;
  cursor: pointer;
  text-decoration: none;
}}

.site-footer {{
  border-top: 1px solid var(--color-border);
  background: color-mix(in srgb, var(--color-surface) 94%, var(--color-accent) 6%);
}}

.site-footer__inner {{
  display: block;
}}

.site-footer .site-nav {{
  margin-bottom: 0.75rem;
}}

.not-found .page-title {{
  color: var(--color-accent);
}}

@media (max-width: 40rem) {{
  .site-header__inner {{
    align-items: flex-start;
    flex-direction: column;
  }}

  .app-main {{
    padding: 1.5rem 1rem 2rem;
  }}
}}
"""


def index_html(plan):
    project = plan.get("project") or {}
    title = _text(project.get("title")) or project.get("name") or "Reconstructed Website"
    language = _text(project.get("language")) or "en"
    description = (
        f"Reconstruction of {title} generated from a validated website specification."
    )
    return f"""<!doctype html>
<html lang="{language}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="{description}" />
    <title>{title}</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
"""


def main_source():
    return """import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
"""


def frontend_files(plan):
    """Every application file this plan generates, by workspace-relative path."""
    pages = [page for page in plan.get("pages") or [] if page.get("id")]
    files = {
        "frontend/index.html": index_html(plan),
        "frontend/src/main.jsx": main_source(),
        "frontend/src/App.jsx": app_source(plan),
        "frontend/src/App.css": app_css(plan),
        "frontend/src/site.js": site_source(plan),
        "frontend/src/router.js": ROUTER_JS,
        "frontend/src/components/SiteHeader.jsx": HEADER_TEMPLATE,
        "frontend/src/components/SiteFooter.jsx": FOOTER_TEMPLATE,
        "frontend/src/components/SiteNav.jsx": NAV_TEMPLATE,
        "frontend/src/components/PageLayout.jsx": PAGE_LAYOUT_TEMPLATE,
        "frontend/src/components/SectionBlock.jsx": SECTION_TEMPLATE,
        "frontend/src/components/ObservedAsset.jsx": ASSET_TEMPLATE,
        "frontend/src/components/ObservedForm.jsx": FORM_TEMPLATE,
        "frontend/src/pages/NotFoundPage.jsx": NOT_FOUND_TEMPLATE,
    }
    for page in pages:
        files[page_file(page["id"])] = page_source(page)
    return files


def route_map(plan):
    """Declared route -> page id, exactly as the plan states it."""
    return {page.get("route", ""): page.get("id", "") for page in plan.get("pages") or [] if page.get("id")}


def resource_names(plan):
    return [snake(resource.get("name", "")) for resource in plan.get("resources") or [] if resource.get("name")]


def resource_api_paths(plan):
    return [plural_name(name) for name in resource_names(plan)]
