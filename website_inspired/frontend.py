"""A generated React application built from a *new* brief, not from the reference.

The Phase 5 shell renders the evidence (section roles, measured text lengths, observed
form controls). This renderer renders a product: every page is a page of the new
brand, every section is composed copy, and every control does something the visitor
can see.

What is fixed here (and tested) is the *shape*: a route table generated from the
brief, one component per page, a shared header/nav/footer, a section component per
content kind, and a stylesheet built from the brief's contrast-checked design tokens.
What is not fixed is the content: it arrives as JSON in ``site.js``.

No reference asset is fetched, embedded or hot-linked. The only occurrence of the
reference URL is a text attribution in the footer, which is why the browser test can
assert that no request reaches the reference host.
"""

import json
import re

APP_VERSION = "website-inspired/1.0"

ROUTER_JS = """// Hash routing: the site is a static bundle, so "/catalogue/" is addressed as
// "#/catalogue/". No server rewrite is needed and a copied link keeps its page.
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

SEARCH_JS = """// Text matching shared by the searchable surfaces. Accents and case are folded so
// "cafe" finds "Café", and every word of the query has to appear somewhere in the
// record, which makes multi-word search behave the way people expect.
export function normalise(text) {
  return String(text || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\\u0300-\\u036f]/g, "");
}

export function matches(haystack, query) {
  const wanted = normalise(query).trim();
  if (!wanted) {
    return true;
  }
  const text = normalise(haystack);
  return wanted.split(/\\s+/).every((term) => text.includes(term));
}

export function initialOf(text, count = 2) {
  return String(text || "")
    .split(/\\s+/)
    .filter(Boolean)
    .slice(0, count)
    .map((word) => word[0].toUpperCase())
    .join("");
}

export function hueOf(text) {
  let hash = 0;
  for (const character of String(text || "")) {
    hash = (hash * 31 + character.charCodeAt(0)) % 360;
  }
  return hash;
}
"""

BAG_CONTEXT_TEMPLATE = """import { createContext, useContext, useMemo, useState } from "react";

const BagContext = createContext(null);

// A single in-memory bag shared by every storefront surface. Nothing is persisted
// and nothing is ordered; the drawer and the header read the same state.
export function BagProvider({ children }) {
  const [entries, setEntries] = useState([]);

  function add(item, quantity = 1) {
    setEntries((current) => {
      const existing = current.find((entry) => entry.id === item.id);
      if (existing) {
        return current.map((entry) =>
          entry.id === item.id ? { ...entry, count: entry.count + quantity } : entry
        );
      }
      return [...current, { id: item.id, name: item.name, price: item.price, count: quantity }];
    });
  }

  function step(itemId, delta) {
    setEntries((current) =>
      current
        .map((entry) => (entry.id === itemId ? { ...entry, count: entry.count + delta } : entry))
        .filter((entry) => entry.count > 0)
    );
  }

  const value = useMemo(() => {
    const count = entries.reduce((total, entry) => total + entry.count, 0);
    const total = entries.reduce((sum, entry) => sum + entry.price * entry.count, 0);
    return { entries, count, total, add, step, clear: () => setEntries([]) };
  }, [entries]);

  return <BagContext.Provider value={value}>{children}</BagContext.Provider>;
}

export function useBag() {
  return useContext(BagContext);
}
"""


APP_TEMPLATE = """import { useEffect, useState } from "react";
import "./App.css";
import { SITE, pageForRoute } from "./site.js";
import { currentRoute } from "./router.js";
import SiteHeader from "./components/SiteHeader.jsx";
import SiteFooter from "./components/SiteFooter.jsx";
import { BagProvider } from "./components/BagContext.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";
__IMPORTS__

// One component per page of the brief. Generated, so this table and the route table
// in site.js cannot drift apart.
const PAGES = {
__REGISTRY__
};

export default function App() {
  const [route, setRoute] = useState(currentRoute());
  const page = pageForRoute(route);
  const PageComponent = page ? PAGES[page.id] : null;

  useEffect(() => {
    function onRouteChange() {
      setRoute(currentRoute());
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", onRouteChange);
    return () => window.removeEventListener("hashchange", onRouteChange);
  }, []);

  useEffect(() => {
    const current = pageForRoute(route);
    document.title = current ? current.title : "Page not found | " + SITE.brand.name;
  }, [route]);

  return (
    <BagProvider>
    <div className="site" data-brief-id={SITE.briefId} data-category={SITE.category}>
      <a className="skip-link" href="#content" onClick={(event) => {
        event.preventDefault();
        const main = document.getElementById("content");
        if (main) {
          main.focus();
          main.scrollIntoView();
        }
      }}>
        Skip to content
      </a>
      <SiteHeader route={route} />
      <main className="app-main" id="content" tabIndex={-1} data-page-id={page ? page.id : "not-found"}>
        {PageComponent ? <PageComponent /> : <NotFoundPage route={route} />}
      </main>
      <SiteFooter />
    </div>
    </BagProvider>
  );
}
"""

site_js_template = """// Generated from a generation brief by __ADAPTER__.
// The brand, the design tokens and the copy are original to this site; the brief
// records which reference observations inspired them (see website_brief.json).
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

HEADER_TEMPLATE = """import { useEffect, useState } from "react";
import { SITE } from "../site.js";
import { href } from "../router.js";
import { useBag } from "./BagContext.jsx";

export default function SiteHeader({ route }) {
  const [open, setOpen] = useState(false);
  const current = SITE.pages.find((page) => page.route === route);
  const { count } = useBag();

  // A navigation click is also a route change; the menu has to close or the new
  // page arrives behind an open panel on a phone.
  useEffect(() => {
    setOpen(false);
  }, [route]);

  return (
    <header className="site-header">
      <div className="site-header__inner">
        <a className="brand" href={href(SITE.home.route)} aria-label={SITE.brand.name + " home"}>
          <span className="brand__mark" aria-hidden="true">{SITE.brand.monogram}</span>
          <span className="brand__text">
            <span className="brand__name">{SITE.brand.name}</span>
            <span className="brand__tagline">{SITE.brand.tagline}</span>
          </span>
        </a>
        <button
          type="button"
          className="menu-toggle"
          aria-expanded={open}
          aria-controls="site-menu"
          data-menu-toggle="true"
          onClick={() => setOpen((value) => !value)}
        >
          <span className="menu-toggle__bars" aria-hidden="true" />
          {open ? "Close" : "Menu"}
        </button>
        <nav className="site-nav" aria-label="Primary">
          <ul className={"site-nav__list" + (open ? " site-nav__list--open" : "")} id="site-menu">
            {SITE.nav.map((item) => {
              const active = item.route === route;
              return (
                <li key={item.route} className="site-nav__item">
                  <a
                    className={active ? "nav-link nav-link--current" : "nav-link"}
                    href={href(item.route)}
                    data-route={item.route}
                    aria-current={active ? "page" : undefined}
                  >
                    {item.label}
                  </a>
                </li>
              );
            })}
          </ul>
        </nav>
        {SITE.commerce ? (
          <a className="header-bag" href={href("/catalogue/")} data-bag-link="true" aria-label={"Bag, " + count + (count === 1 ? " item" : " items")}>
            <span className="header-bag__label">Bag</span>
            <span className="header-bag__count" data-bag-header-count={count}>{count}</span>
          </a>
        ) : null}
      </div>
      {current ? <span className="site-header__progress" aria-hidden="true" /> : null}
    </header>
  );
}
"""

FOOTER_TEMPLATE = """import { SITE } from "../site.js";
import { href } from "../router.js";

export default function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="site-footer__inner">
        <div className="site-footer__brand">
          <span className="brand__mark brand__mark--footer" aria-hidden="true">{SITE.brand.monogram}</span>
          <p className="site-footer__name">{SITE.brand.name}</p>
          <p className="site-footer__blurb">{SITE.brand.description}</p>
        </div>
        <nav className="site-footer__nav" aria-label="Footer">
          <ul className="site-footer__list">
            {SITE.nav.map((item) => (
              <li key={"footer-" + item.route}>
                <a className="footer-link" href={href(item.route)}>{item.label}</a>
              </li>
            ))}
          </ul>
        </nav>
        <div className="site-footer__notes">
          <p data-inspired-by={SITE.inspiredBy.url}>
            {SITE.inspiredBy.statement}
          </p>
          <p className="site-footer__fine">{SITE.disclaimers.sample}</p>
          <p className="site-footer__fine">© {new Date().getFullYear()} {SITE.brand.name}. Built as a demonstration.</p>
        </div>
      </div>
    </footer>
  );
}
"""

PAGE_TEMPLATE = """import { SITE } from "../site.js";
import PageLayout from "../components/PageLayout.jsx";

// Page "__PAGE_ID__" of this site. The page reads its own record from the brief's
// data module, so the component, the route and the copy cannot disagree.
export default function __NAME__() {
  const page = SITE.pages.find((entry) => entry.id === "__PAGE_ID__");
  return <PageLayout page={page} />;
}
"""

PAGE_LAYOUT_TEMPLATE = """import Section from "./Section.jsx";
import DocsNav from "./DocsNav.jsx";

export default function PageLayout({ page }) {
  if (!page) {
    return null;
  }
  const first = page.sections[0];
  const firstIsLead = first && (first.kind === "hero" || first.kind === "article" || first.kind === "product");
  const body = (
    <>
      {firstIsLead ? null : (
        <header className="page-header">
          <p className="page-header__eyebrow">{page.navLabel}</p>
          <h1 className="page-header__title">{page.title}</h1>
          <p className="page-header__summary">{page.summary}</p>
        </header>
      )}
      <div className="page__sections">
        {page.sections.map((section, index) => (
          <Section key={page.id + "-section-" + index} section={section} index={index} />
        ))}
      </div>
    </>
  );
  if (page.layout === "docs") {
    return (
      <article className="page page--docs" data-page-id={page.id} data-route={page.route}>
        <DocsNav current={page.id} />
        <div className="page__body">{body}</div>
      </article>
    );
  }
  return (
    <article className="page" data-page-id={page.id} data-route={page.route}>
      {body}
    </article>
  );
}
"""

SECTION_TEMPLATE = """import Hero from "./Hero.jsx";
import Features from "./Features.jsx";
import Steps from "./Steps.jsx";
import Faq from "./Faq.jsx";
import Quotes from "./Quotes.jsx";
import CallToAction from "./CallToAction.jsx";
import Split from "./Split.jsx";
import Stats from "./Stats.jsx";
import Products from "./Products.jsx";
import Articles from "./Articles.jsx";
import Modules from "./Modules.jsx";
import Releases from "./Releases.jsx";
import ContactForm from "./ContactForm.jsx";
import Newsletter from "./Newsletter.jsx";
import Article from "./Article.jsx";
import Topics from "./Topics.jsx";
import CodeBlock from "./CodeBlock.jsx";
import Pager from "./Pager.jsx";
import Collections from "./Collections.jsx";
import ProductDetail from "./ProductDetail.jsx";

// Every content kind the brief can emit has exactly one renderer. A kind without a
// renderer fails generation, so this table is the contract between the two stages.
const RENDERERS = {
  hero: Hero,
  features: Features,
  steps: Steps,
  faq: Faq,
  quotes: Quotes,
  cta: CallToAction,
  split: Split,
  stats: Stats,
  products: Products,
  articles: Articles,
  modules: Modules,
  releases: Releases,
  contact: ContactForm,
  newsletter: Newsletter,
  article: Article,
  topics: Topics,
  code: CodeBlock,
  pager: Pager,
  collections: Collections,
  product: ProductDetail,
};

export default function Section({ section, index }) {
  const Renderer = RENDERERS[section.kind];
  if (!Renderer) {
    return null;
  }
  return <Renderer section={section} index={index} />;
}
"""

HERO_TEMPLATE = """import { href } from "../router.js";
import { SITE } from "../site.js";
import Cover from "./Cover.jsx";

export default function Hero({ section, index }) {
  const Heading = index === 0 ? "h1" : "h2";
  return (
    <section className="hero" data-section-kind="hero">
      <div className="hero__copy">
        <p className="hero__eyebrow">{section.eyebrow}</p>
        <Heading className="hero__headline">{section.headline}</Heading>
        <p className="hero__body">{section.body}</p>
        <div className="hero__actions">
          {section.primary ? (
            <a className="button" href={href(section.primary.route)}>{section.primary.label}</a>
          ) : null}
          {section.secondary ? (
            <a className="button button--ghost" href={href(section.secondary.route)}>{section.secondary.label}</a>
          ) : null}
        </div>
        {section.highlights && section.highlights.length ? (
          <ul className="hero__highlights">
            {section.highlights.map((item) => (
              <li key={item} className="hero__highlight">{item}</li>
            ))}
          </ul>
        ) : null}
      </div>
      {section.lookbook && section.lookbook.length ? (
        <div className="hero__lookbook" aria-label="A few pieces from the collection">
          {section.lookbook.map((item, index) => (
            <a className={"hero__lookbook-card hero__lookbook-card--" + index} href={href(item.route)} key={item.id}>
              <Cover label={item.name} seed={item.id} motif={item.motif} />
              <span className="hero__lookbook-name">{item.name}</span>
            </a>
          ))}
        </div>
      ) : (
        <div className="hero__art" aria-hidden="true">
          <span className="hero__art-mark">{SITE.brand.monogram}</span>
          <span className="hero__art-orbit hero__art-orbit--one" />
          <span className="hero__art-orbit hero__art-orbit--two" />
          <span className="hero__art-grid" />
        </div>
      )}
    </section>
  );
}
"""

FEATURES_TEMPLATE = """export default function Features({ section }) {
  return (
    <section className="section section--features" data-section-kind="features">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        {section.intro ? <p className="section__intro">{section.intro}</p> : null}
      </header>
      <div className="card-grid">
        {section.items.map((item, index) => (
          <article className="card" key={item.title}>
            <p className="card__index" aria-hidden="true">{String(index + 1).padStart(2, "0")}</p>
            <h3 className="card__title">{item.title}</h3>
            <p className="card__body">{item.body}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
"""

STEPS_TEMPLATE = """export default function Steps({ section }) {
  return (
    <section className="section section--steps" data-section-kind="steps">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
      </header>
      <ol className="steps" data-step-count={section.items.length}>
        {section.items.map((item) => (
          <li className="step" key={item.title}>
            <h3 className="step__title">{item.title}</h3>
            <p className="step__body">{item.body}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
"""

FAQ_TEMPLATE = """export default function Faq({ section }) {
  return (
    <section className="section section--faq" data-section-kind="faq">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
      </header>
      <div className="faq" data-faq-count={section.items.length}>
        {section.items.map((item) => (
          <details className="faq__item" key={item.question}>
            <summary className="faq__question">{item.question}</summary>
            <p className="faq__answer">{item.answer}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
"""

QUOTES_TEMPLATE = """export default function Quotes({ section }) {
  return (
    <section className="section section--quotes" data-section-kind="quotes">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
      </header>
      <div className="quotes">
        {section.items.map((item) => (
          <figure className="quote" key={item.quote}>
            <blockquote className="quote__text">{item.quote}</blockquote>
            <figcaption className="quote__who">{item.attribution}</figcaption>
          </figure>
        ))}
      </div>
      {section.disclaimer ? <p className="disclaimer" data-disclaimer="quotes">{section.disclaimer}</p> : null}
    </section>
  );
}
"""

CTA_TEMPLATE = """import { href } from "../router.js";

export default function CallToAction({ section }) {
  return (
    <section className="cta" data-section-kind="cta">
      <div className="cta__copy">
        <h2 className="cta__headline">{section.headline}</h2>
        <p className="cta__body">{section.body}</p>
      </div>
      {section.cta ? (
        <a className="button button--inverse" href={href(section.cta.route)}>{section.cta.label}</a>
      ) : null}
    </section>
  );
}
"""

SPLIT_TEMPLATE = """export default function Split({ section }) {
  return (
    <section className="section section--split" data-section-kind="split">
      <div className="split">
        <div className="split__main">
          <h2 className="section__title">{section.title}</h2>
          <p className="split__body">{section.body}</p>
          <ul className="split__bullets">
            {section.bullets.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
        {section.aside ? (
          <aside className="split__aside">
            <h3 className="split__aside-title">{section.aside.title}</h3>
            <p className="split__aside-body">{section.aside.body}</p>
          </aside>
        ) : null}
      </div>
    </section>
  );
}
"""

STATS_TEMPLATE = """export default function Stats({ section }) {
  return (
    <section className="section section--stats" data-section-kind="stats">
      <dl className="stats">
        {section.items.map((item) => (
          <div className="stat" key={item.label}>
            <dt className="stat__label">{item.label}</dt>
            <dd className="stat__value">{item.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
"""

COVER_TEMPLATE = """import { hueOf } from "../search.js";

// Original cover art, generated rather than fetched: a deterministic palette per
// product and an abstract motif for its kind. No photography, no remote request.
export default function Cover({ label, seed, motif = "book", large = false }) {
  const hue = hueOf(seed || label);
  return (
    <div
      className={"cover cover--" + motif + (large ? " cover--large" : "")}
      style={{ "--cover-hue": hue }}
      role="img"
      aria-label={label + " — illustrated product art"}
    >
      <span className="cover__wash" />
      <span className="cover__shape cover__shape--a" />
      <span className="cover__shape cover__shape--b" />
      <span className="cover__shape cover__shape--c" />
      <span className="cover__stitch" />
      <span className="cover__label">{label}</span>
    </div>
  );
}
"""

COLLECTIONS_TEMPLATE = """import { href } from "../router.js";

export default function Collections({ section }) {
  return (
    <section className="section section--collections" data-section-kind="collections">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        {section.intro ? <p className="section__intro">{section.intro}</p> : null}
      </header>
      <div className="collection-grid">
        {(section.items || []).map((item, index) => (
          <a
            className={"collection-card collection-card--" + (item.art || "default")}
            href={href(item.route)}
            key={item.route}
            data-collection={item.art || index}
          >
            <span className="collection-card__art" aria-hidden="true">
              <span className="collection-card__orb" />
              <span className="collection-card__line" />
            </span>
            <span className="collection-card__body">
              <span className="collection-card__index">{String(index + 1).padStart(2, "0")}</span>
              <span className="collection-card__title">{item.label}</span>
              <span className="collection-card__blurb">{item.blurb}</span>
              <span className="collection-card__link">Explore →</span>
            </span>
          </a>
        ))}
      </div>
    </section>
  );
}
"""


PRODUCTS_TEMPLATE = """import { useMemo, useState } from "react";
import { matches } from "../search.js";
import Cover from "./Cover.jsx";
import { SITE } from "../site.js";
import { href } from "../router.js";
import { useBag } from "./BagContext.jsx";

const SORT_LABELS = {
  curated: "Curated order",
  "price-asc": "Price: low to high",
  "price-desc": "Price: high to low",
  title: "Title: A to Z",
};

export default function Products({ section }) {
  const [query, setQuery] = useState("");
  const [shelf, setShelf] = useState("");
  const [sort, setSort] = useState("curated");
  const { entries: bag, count, total, add: addToBag, step, clear: clearBag } = useBag();
  const currency = section.currency || "£";
  const shelves = section.filters || [];

  const results = useMemo(() => {
    const found = (section.items || []).filter((item) => {
      const haystack = [item.name, item.author, item.category, item.blurb].join(" ");
      return matches(haystack, query) && (!shelf || item.category === shelf);
    });
    const copy = [...found];
    if (sort === "price-asc") {
      copy.sort((a, b) => a.price - b.price || a.name.localeCompare(b.name));
    } else if (sort === "price-desc") {
      copy.sort((a, b) => b.price - a.price || a.name.localeCompare(b.name));
    } else if (sort === "title") {
      copy.sort((a, b) => a.name.localeCompare(b.name));
    }
    return copy;
  }, [section.items, query, shelf, sort]);

  function reset() {
    setQuery("");
    setShelf("");
    setSort("curated");
  }

  return (
    <section className="section section--products" data-section-kind="products">
      {section.title ? (
        <header className="section__header">
          <h2 className="section__title">{section.title}</h2>
          {section.intro ? <p className="section__intro">{section.intro}</p> : null}
        </header>
      ) : null}

      <div className="catalogue-tools">
        {section.search_label ? (
          <label className="field field--search">
            <span className="field__label">{section.search_label}</span>
            <input
              type="search"
              value={query}
              data-search="products"
              placeholder="Try a name, a maker or a collection"
              onChange={(event) => setQuery(event.target.value)}
            />
          </label>
        ) : null}
        {shelves.length ? (
          <div className="chips" role="group" aria-label={section.filter_label || "Filter"}>
            <button
              type="button"
              className={"chip" + (shelf === "" ? " chip--active" : "")}
              aria-pressed={shelf === ""}
              data-shelf=""
              onClick={() => setShelf("")}
            >
              {section.filter_all_label || "All"}
            </button>
            {shelves.map((entry) => (
              <button
                type="button"
                key={entry}
                className={"chip" + (shelf === entry ? " chip--active" : "")}
                aria-pressed={shelf === entry}
                data-shelf={entry}
                onClick={() => setShelf(entry)}
              >
                {entry}
              </button>
            ))}
          </div>
        ) : null}
        {section.sort ? (
          <label className="field field--sort">
            <span className="field__label">Sort</span>
            <select value={sort} data-sort="products" onChange={(event) => setSort(event.target.value)}>
              {Object.entries(SORT_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </label>
        ) : null}
      </div>

      <p className="results-line" data-results-count={results.length}>
        {results.length} of {(section.items || []).length} {section.item_noun || "pieces"}
        {shelf ? " in " + shelf : ""}
        {query ? " matching “" + query + "”" : ""}
      </p>

      {results.length === 0 ? (
        <div className="empty-state" data-empty-state="products">
          <p>Nothing here matches that search.</p>
          <button type="button" className="button button--ghost" onClick={reset}>Clear the search</button>
        </div>
      ) : (
        <div className="product-grid" data-product-count={results.length}>
          {results.map((item) => (
            <article className="product" key={item.id} data-product-id={item.id} data-product-shelf={item.category}>
              <a className="product__art-link" href={href(item.route)} data-product-link={item.id} aria-label={"View " + item.name}>
                <Cover label={item.name} seed={item.id} motif={item.motif} />
              </a>
              <div className="product__body">
                <p className="product__shelf">{item.category}</p>
                <h3 className="product__title"><a href={href(item.route)} data-product-link={item.id}>{item.name}</a></h3>
                <p className="product__author">{item.maker || item.author}</p>
                <p className="product__blurb">{item.blurb}</p>
                <p className="product__meta">
                  <span className="product__price" data-price={item.price}>
                    {currency}{item.price.toFixed(2)}
                  </span>
                  <span className="product__rating" aria-label={item.rating + " out of 5"}>
                    {"●".repeat(item.rating)}{"○".repeat(5 - item.rating)}
                  </span>
                </p>
                {section.cart ? (
                  <button
                    type="button"
                    className="button button--small"
                    data-add-id={item.id}
                    onClick={() => addToBag(item)}
                  >
                    Add to bag
                  </button>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      )}

      {section.cart ? (
        <aside className="bag" id="bag" aria-label="Bag">
          <div className="bag__header">
            <h3 className="bag__title">Your bag</h3>
            <p className="bag__summary" data-bag-count={count}>
              {count === 0 ? "Empty" : count + (count === 1 ? " item" : " items") + " · " + currency + total.toFixed(2)}
            </p>
          </div>
          {count === 0 ? (
            <p className="bag__empty">Items you add appear here. Nothing is ordered and nothing is charged.</p>
          ) : (
            <>
              <ul className="bag__list">
                {bag.map((entry) => (
                  <li className="bag__item" key={entry.id} data-bag-item={entry.id}>
                    <span className="bag__name">{entry.name}</span>
                    <span className="bag__qty">
                      <button type="button" className="bag__step" aria-label={"One fewer " + entry.name} data-bag-step={entry.id + ":down"} onClick={() => step(entry.id, -1)}>−</button>
                      <span data-bag-qty={entry.id}>{entry.count}</span>
                      <button type="button" className="bag__step" aria-label={"One more " + entry.name} data-bag-step={entry.id + ":up"} onClick={() => step(entry.id, 1)}>+</button>
                    </span>
                    <span className="bag__line">{currency}{(entry.price * entry.count).toFixed(2)}</span>
                  </li>
                ))}
              </ul>
              <button type="button" className="button button--ghost button--small" data-bag-clear="true" onClick={clearBag}>
                Empty the bag
              </button>
            </>
          )}
          <p className="bag__note">{SITE.disclaimers.bag}</p>
        </aside>
      ) : null}

      <p className="disclaimer">{SITE.disclaimers.sample}</p>
    </section>
  );
}
"""

PRODUCT_DETAIL_TEMPLATE = """import { useState } from "react";
import Cover from "./Cover.jsx";
import { useBag } from "./BagContext.jsx";
import { href } from "../router.js";
import { SITE } from "../site.js";

export default function ProductDetail({ section }) {
  const item = section.product;
  const currency = section.currency || "£";
  const [quantity, setQuantity] = useState(1);
  const [added, setAdded] = useState(false);
  const { add, count } = useBag();
  const related = section.related || [];

  function addToBag() {
    add(item, quantity);
    setAdded(true);
  }

  return (
    <article className="product-detail" data-product-detail={item.id} data-product-shelf={item.category}>
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <a href={href("/")}>Home</a>
        <span aria-hidden="true">/</span>
        <a href={href("/catalogue/")}>Shop</a>
        <span aria-hidden="true">/</span>
        <span aria-current="page">{item.name}</span>
      </nav>

      <div className="product-detail__grid">
        <div className="product-detail__gallery">
          <Cover label={item.name} seed={item.id} motif={item.motif} large />
          <p className="product-detail__art-note">Original illustrated artwork. Every piece is finished by hand, so small variations are part of it.</p>
        </div>
        <div className="product-detail__info">
          <p className="product-detail__eyebrow">{item.category}</p>
          <h1 className="product-detail__title">{item.name}</h1>
          <p className="product-detail__maker">Made by {item.maker || item.author}</p>
          <p className="product-detail__price" data-price={item.price}>{currency}{item.price.toFixed(2)}</p>
          <p className="product-detail__blurb">{item.blurb}</p>
          <ul className="product-detail__details">
            {(section.details || []).map((detail) => <li key={detail}>{detail}</li>)}
          </ul>
          <div className="product-detail__buy">
            <div className="quantity" role="group" aria-label="Quantity">
              <button type="button" data-quantity="down" aria-label="One fewer" onClick={() => setQuantity((value) => Math.max(1, value - 1))}>−</button>
              <span data-quantity-value={quantity}>{quantity}</span>
              <button type="button" data-quantity="up" aria-label="One more" onClick={() => setQuantity((value) => Math.min(9, value + 1))}>+</button>
            </div>
            <button type="button" className="button button--large" data-add-id={item.id} onClick={addToBag}>Add to bag</button>
          </div>
          {added ? (
            <p className="product-detail__added" data-added-status={item.id}>
              Added to your bag. <a href={href("/catalogue/") + "#bag"}>View the bag ({count})</a>
            </p>
          ) : null}
          <p className="product-detail__note">{SITE.disclaimers.bag}</p>
        </div>
      </div>

      {related.length ? (
        <section className="product-detail__related">
          <header className="section__header">
            <h2 className="section__title">Goes well with</h2>
            <p className="section__intro">More pieces from the same small collection.</p>
          </header>
          <div className="product-grid">
            {related.map((entry) => (
              <article className="product" key={entry.id} data-related-id={entry.id}>
                <a className="product__art-link" href={href(entry.route)} aria-label={"View " + entry.name}>
                  <Cover label={entry.name} seed={entry.id} motif={entry.motif} />
                </a>
                <div className="product__body">
                  <p className="product__shelf">{entry.category}</p>
                  <h3 className="product__title"><a href={href(entry.route)}>{entry.name}</a></h3>
                  <p className="product__price">{currency}{entry.price.toFixed(2)}</p>
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}
    </article>
  );
}
"""

ARTICLES_TEMPLATE = """import { useMemo, useState } from "react";
import { matches } from "../search.js";
import { href } from "../router.js";

export default function Articles({ section }) {
  const [query, setQuery] = useState("");
  const [tag, setTag] = useState("");
  const [saved, setSaved] = useState([]);
  const items = section.items || [];
  const tags = section.filters || [];
  const featured = section.featured || null;

  const results = useMemo(
    () =>
      items.filter((item) => {
        const haystack = [item.title, item.summary, item.tag, item.meta].join(" ");
        return matches(haystack, query) && (!tag || item.tag === tag);
      }),
    [items, query, tag]
  );

  function toggleSaved(item) {
    setSaved((current) =>
      current.some((entry) => entry.id === item.id)
        ? current.filter((entry) => entry.id !== item.id)
        : [...current, { id: item.id, title: item.title }]
    );
  }

  const isGuide = section.variant === "guide";

  return (
    <section className="section section--articles" data-section-kind="articles">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        {section.intro ? <p className="section__intro">{section.intro}</p> : null}
      </header>

      {featured ? (
        <article className="featured" data-featured-id={featured.id}>
          <div className="featured__copy">
            <p className="featured__tag">{featured.tag}</p>
            <h3 className="featured__title">{featured.title}</h3>
            <p className="featured__summary">{featured.summary}</p>
            <p className="featured__meta">{featured.meta}</p>
          </div>
          <div className="featured__side">
            <p className="featured__sample">
              A sample story for this demonstration site. The full text is not included.
            </p>
            {section.cta ? (
              <a className="button button--ghost button--small" href={href(section.cta.route)}>{section.cta.label}</a>
            ) : null}
          </div>
        </article>
      ) : null}

      <div className="catalogue-tools">
        {section.search_label ? (
          <label className="field field--search">
            <span className="field__label">{section.search_label}</span>
            <input
              type="search"
              value={query}
              data-search="articles"
              placeholder={isGuide ? "Try a topic or a task" : "Try a subject, an author or a word"}
              onChange={(event) => setQuery(event.target.value)}
            />
          </label>
        ) : null}
        {tags.length ? (
          <div className="chips" role="group" aria-label={section.filter_label || "Filter"}>
            <button
              type="button"
              className={"chip" + (tag === "" ? " chip--active" : "")}
              aria-pressed={tag === ""}
              data-tag=""
              onClick={() => setTag("")}
            >
              Everything
            </button>
            {tags.map((entry) => (
              <button
                type="button"
                key={entry}
                className={"chip" + (tag === entry ? " chip--active" : "")}
                aria-pressed={tag === entry}
                data-tag={entry}
                onClick={() => setTag(entry)}
              >
                {entry}
              </button>
            ))}
          </div>
        ) : null}
      </div>

      <p className="results-line" data-results-count={results.length}>
        {results.length} of {items.length} {isGuide ? "guides" : "stories"}
        {tag ? " in " + tag : ""}
      </p>

      {results.length === 0 ? (
        <div className="empty-state" data-empty-state="articles">
          <p>Nothing here matches that yet.</p>
          <button
            type="button"
            className="button button--ghost"
            onClick={() => {
              setQuery("");
              setTag("");
            }}
          >
            Clear the search
          </button>
        </div>
      ) : (
        <div className="article-grid" data-article-count={results.length}>
          {results.map((item) => {
            const isSaved = saved.some((entry) => entry.id === item.id);
            return (
              <article className="article" key={item.id} data-article-id={item.id} data-article-tag={item.tag}>
                <div className="article__head">
                  <p className="article__tag">{item.tag}</p>
                  <p className="article__meta">{item.meta}</p>
                </div>
                <h3 className="article__title">
                  {item.route ? (
                    <a href={href(item.route)} data-story-link={item.id}>{item.title}</a>
                  ) : (
                    item.title
                  )}
                </h3>
                <p className="article__summary">{item.summary}</p>
                <button
                  type="button"
                  className={"save" + (isSaved ? " save--active" : "")}
                  aria-pressed={isSaved}
                  data-save-id={item.id}
                  onClick={() => toggleSaved(item)}
                >
                  {isSaved ? "Saved to list" : "Save to list"}
                </button>
              </article>
            );
          })}
        </div>
      )}

      <aside className="reading-list" aria-label="Reading list">
        <p className="reading-list__summary" data-saved-count={saved.length}>
          Reading list: {saved.length} {saved.length === 1 ? "item" : "items"}
        </p>
        {saved.length ? (
          <ul className="reading-list__items" data-saved-list="true">
            {saved.map((entry) => (
              <li key={entry.id}>{entry.title}</li>
            ))}
          </ul>
        ) : (
          <p className="reading-list__empty">Save something to keep it here while you read.</p>
        )}
      </aside>
    </section>
  );
}
"""

MODULES_TEMPLATE = """import { useMemo, useState } from "react";
import { matches } from "../search.js";

export default function Modules({ section }) {
  const [query, setQuery] = useState("");
  const results = useMemo(
    () =>
      (section.items || []).filter((item) =>
        matches([item.name, item.summary, item.since].join(" "), query)
      ),
    [section.items, query]
  );

  return (
    <section className="section section--modules" data-section-kind="modules">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        {section.intro ? <p className="section__intro">{section.intro}</p> : null}
      </header>
      {section.search_label ? (
        <label className="field field--search">
          <span className="field__label">{section.search_label}</span>
          <input
            type="search"
            value={query}
            data-search="modules"
            placeholder="A method name or a task"
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
      ) : null}
      <p className="results-line" data-results-count={results.length}>
        {results.length} of {(section.items || []).length} entries
      </p>
      {results.length === 0 ? (
        <div className="empty-state" data-empty-state="modules">
          <p>No entry matches that. Try a shorter word.</p>
        </div>
      ) : (
        <ul className="modules" data-module-count={results.length}>
          {results.map((item) => (
            <li className="module" key={item.name}>
              <div className="module__head">
                <code className="module__name">{item.name}</code>
                <span className="badge">since {item.since}</span>
              </div>
              <p className="module__summary">{item.summary}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
"""

RELEASES_TEMPLATE = """export default function Releases({ section }) {
  return (
    <section className="section section--releases" data-section-kind="releases">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
      </header>
      <ol className="releases" data-release-count={section.items.length}>
        {section.items.map((item) => (
          <li className="release" key={item.version} data-release={item.version}>
            <div className="release__head">
              <span className="release__version">{item.version}</span>
              <time className="release__date">{item.date}</time>
            </div>
            <ul className="release__notes">
              {item.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </section>
  );
}
"""

CONTACT_TEMPLATE = """import { useState } from "react";
import { SITE } from "../site.js";

const EMAIL = /^[^\\s@]+@[^\\s@]+\\.[^\\s@]{2,}$/;

export default function ContactForm({ section }) {
  const [values, setValues] = useState({ subject: section.subjects[0] || "" });
  const [errors, setErrors] = useState({});
  const [sent, setSent] = useState(false);

  function update(name, value) {
    setValues((current) => ({ ...current, [name]: value }));
    setErrors((current) => ({ ...current, [name]: "" }));
    setSent(false);
  }

  function validate() {
    const found = {};
    for (const field of section.fields) {
      const value = String(values[field.name] || "").trim();
      if (field.required && !value) {
        found[field.name] = field.label + " is required.";
      } else if (field.type === "email" && value && !EMAIL.test(value)) {
        found[field.name] = "That does not look like an email address.";
      } else if (field.min_length && value.length < field.min_length) {
        found[field.name] = field.label + " needs at least " + field.min_length + " characters.";
      }
    }
    return found;
  }

  function submit(event) {
    event.preventDefault();
    const found = validate();
    setErrors(found);
    setSent(Object.keys(found).length === 0);
  }

  return (
    <section className="section section--contact" data-section-kind="contact">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        <p className="section__intro">{section.body}</p>
      </header>
      <form className="contact-form" noValidate onSubmit={submit} data-contact-form="true">
        {section.subjects && section.subjects.length ? (
          <label className="field">
            <span className="field__label">What is this about?</span>
            <select
              name="subject"
              value={values.subject || ""}
              data-contact-subject="true"
              onChange={(event) => update("subject", event.target.value)}
            >
              {section.subjects.map((subject) => (
                <option key={subject} value={subject}>{subject}</option>
              ))}
            </select>
          </label>
        ) : null}
        {section.fields.map((field) => (
          <label className="field" key={field.name}>
            <span className="field__label">
              {field.label}
              {field.required ? <span className="field__required"> (required)</span> : null}
            </span>
            {field.type === "textarea" ? (
              <textarea
                name={field.name}
                rows={5}
                value={values[field.name] || ""}
                aria-invalid={errors[field.name] ? "true" : undefined}
                data-contact-field={field.name}
                onChange={(event) => update(field.name, event.target.value)}
              />
            ) : (
              <input
                type={field.type === "email" ? "email" : "text"}
                name={field.name}
                value={values[field.name] || ""}
                aria-invalid={errors[field.name] ? "true" : undefined}
                data-contact-field={field.name}
                onChange={(event) => update(field.name, event.target.value)}
              />
            )}
            {errors[field.name] ? (
              <span className="field__error" role="alert" data-field-error={field.name}>
                {errors[field.name]}
              </span>
            ) : null}
          </label>
        ))}
        <button type="submit" className="button" data-contact-submit="true">{section.submit_label}</button>
        <p className="form-note">{section.note}</p>
        {sent ? (
          <p className="form-success" role="status" data-form-status="sent">
            Thank you — your message is ready for {section.brand}. Nothing was sent anywhere: this demonstration site keeps
            the message in the page.
          </p>
        ) : null}
      </form>
      <p className="disclaimer">{SITE.disclaimers.form}</p>
    </section>
  );
}
"""

NEWSLETTER_TEMPLATE = """import { useState } from "react";
import { SITE } from "../site.js";

const EMAIL = /^[^\\s@]+@[^\\s@]+\\.[^\\s@]{2,}$/;

export default function Newsletter({ section }) {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState("idle");
  const [message, setMessage] = useState("");

  function submit(event) {
    event.preventDefault();
    if (!EMAIL.test(email.trim())) {
      setStatus("error");
      setMessage("Enter an email address we can actually reach.");
      return;
    }
    setStatus("done");
    setMessage("You are on the list for this demonstration site. Nothing was sent to a server.");
  }

  return (
    <section className="section section--newsletter" data-section-kind="newsletter">
      <div className="newsletter">
        <div className="newsletter__copy">
          <h2 className="section__title">{section.title}</h2>
          <p className="section__intro">{section.body}</p>
        </div>
        <form className="newsletter__form" noValidate onSubmit={submit} data-newsletter-form="true">
          <label className="field">
            <span className="field__label">{section.label}</span>
            <input
              type="email"
              value={email}
              data-newsletter-email="true"
              aria-invalid={status === "error" ? "true" : undefined}
              onChange={(event) => {
                setEmail(event.target.value);
                setStatus("idle");
                setMessage("");
              }}
            />
          </label>
          <button type="submit" className="button" data-newsletter-submit="true">{section.cta}</button>
          {message ? (
            <p
              className={status === "error" ? "field__error" : "form-success"}
              role={status === "error" ? "alert" : "status"}
              data-newsletter-status={status}
            >
              {message}
            </p>
          ) : null}
          <p className="form-note">{section.note}</p>
          <p className="disclaimer">{SITE.disclaimers.form}</p>
        </form>
      </div>
    </section>
  );
}
"""

DOCS_NAV_TEMPLATE = """import { href } from "../router.js";
import { SITE } from "../site.js";

// The documentation sidebar is generated from the brief's docs pages, so a page and
// its navigation come from the same record and cannot disagree.
export default function DocsNav({ current }) {
  const groups = SITE.docsNav || [];
  if (!groups.length) {
    return null;
  }
  return (
    <aside className="docs-nav" aria-label="Documentation">
      <a className="docs-nav__home" href={href(SITE.home.route)}>{SITE.brand.monogram} docs</a>
      {groups.map((group) => (
        <section className="docs-nav__group" key={group.label}>
          <h2 className="docs-nav__label">{group.label}</h2>
          <ul className="docs-nav__list">
            {group.items.map((item) => (
              <li key={item.route}>
                <a
                  className={"docs-nav__link" + (item.page_id === current ? " docs-nav__link--active" : "")}
                  href={href(item.route)}
                  data-docs-link={item.page_id}
                  aria-current={item.page_id === current ? "page" : undefined}
                >
                  {item.label}
                </a>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </aside>
  );
}
"""

ARTICLE_TEMPLATE = """import { href } from "../router.js";
import CodeBlock from "./CodeBlock.jsx";

function Block({ block }) {
  if (block.type === "h2") {
    return <h2 className="article-body__heading">{block.text}</h2>;
  }
  if (block.type === "h3") {
    return <h3 className="article-body__subheading">{block.text}</h3>;
  }
  if (block.type === "quote") {
    return (
      <blockquote className="article-body__quote">
        <p>{block.text}</p>
        {block.attribution ? <cite>{block.attribution}</cite> : null}
      </blockquote>
    );
  }
  if (block.type === "list") {
    return (
      <ul className="article-body__list">
        {block.items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    );
  }
  if (block.type === "code") {
    return <CodeBlock section={{ code: block.code, language: block.language, caption: block.caption }} compact />;
  }
  return <p className="article-body__paragraph">{block.text}</p>;
}

export default function Article({ section }) {
  const isEditorial = Boolean(section.author);
  return (
    <section className={"article-body" + (isEditorial ? " article-body--editorial" : "")} data-section-kind="article">
      <header className="article-body__head">
        {section.tag ? <p className="article-body__tag">{section.tag}</p> : null}
        <h1 className="article-body__title">{section.title}</h1>
        <p className="article-body__dek">{section.dek}</p>
        {isEditorial ? (
          <p className="article-body__meta" data-article-meta="true">
            {section.author} · {section.published} · {section.reading_time}
          </p>
        ) : null}
        {section.sample_note ? (
          <p className="article-body__sample" data-sample-note="true">{section.sample_note}</p>
        ) : null}
      </header>
      <div className="article-body__content">
        {section.blocks.map((block, index) => (
          <Block key={section.title + "-block-" + index} block={block} />
        ))}
      </div>
      {section.related && section.related.length ? (
        <aside className="article-body__related" aria-label="Related stories">
          <h2 className="article-body__related-title">Related</h2>
          <ul>
            {section.related.map((entry) => (
              <li key={entry.route}>
                <a href={href(entry.route)} data-related-link={entry.route}>{entry.title}</a>
                <span>{entry.tag}</span>
              </li>
            ))}
          </ul>
        </aside>
      ) : null}
    </section>
  );
}
"""

TOPICS_TEMPLATE = """import { href } from "../router.js";

export default function Topics({ section }) {
  return (
    <section className="section section--topics" data-section-kind="topics">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        {section.intro ? <p className="section__intro">{section.intro}</p> : null}
      </header>
      <div className="topic-grid">
        {section.items.map((item) => (
          <a className="topic-card" key={item.route} href={href(item.route)} data-topic-link={item.route}>
            <p className="topic-card__count">{item.count} {item.count === 1 ? "story" : "stories"}</p>
            <h3 className="topic-card__title">{item.label}</h3>
            <p className="topic-card__blurb">{item.blurb}</p>
          </a>
        ))}
      </div>
    </section>
  );
}
"""

CODE_TEMPLATE = """import { useState } from "react";

export default function CodeBlock({ section, compact = false }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(section.code);
    } catch (error) {
      // Clipboard access can be denied; the button still reports what it did.
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  }

  return (
    <figure className={"code-block" + (compact ? " code-block--compact" : "")} data-section-kind={compact ? undefined : "code"}>
      <header className="code-block__head">
        <p className="code-block__caption">{section.caption || section.language || "code"}</p>
        <button type="button" className="code-block__copy" data-copy-code onClick={copy} aria-label="Copy code">
          {copied ? "Copied" : "Copy"}
        </button>
      </header>
      {section.title ? <p className="code-block__title">{section.title}</p> : null}
      <pre className="code-block__pre"><code data-code-language={section.language || "text"}>{section.code}</code></pre>
      {section.note ? <figcaption className="code-block__note">{section.note}</figcaption> : null}
    </figure>
  );
}
"""

PAGER_TEMPLATE = """import { href } from "../router.js";

export default function Pager({ section }) {
  if (!section.prev && !section.next) {
    return null;
  }
  return (
    <nav className="pager" aria-label="Previous and next pages" data-section-kind="pager">
      {section.prev ? (
        <a className="pager__link pager__link--prev" href={href(section.prev.route)} data-pager="prev">
          <span className="pager__label">Previous</span>
          <span className="pager__title">{section.prev.label}</span>
        </a>
      ) : null}
      {section.next ? (
        <a className="pager__link pager__link--next" href={href(section.next.route)} data-pager="next">
          <span className="pager__label">Next</span>
          <span className="pager__title">{section.next.label}</span>
        </a>
      ) : null}
    </nav>
  );
}
"""

NOT_FOUND_TEMPLATE = """import { SITE } from "../site.js";
import { href } from "../router.js";

export default function NotFoundPage({ route }) {
  return (
    <article className="page not-found" data-page-id="not-found" data-route="not-found">
      <header className="page-header">
        <p className="page-header__eyebrow">404</p>
        <h1 className="page-header__title">That page is not on this site</h1>
        <p className="page-header__summary">
          Nothing here answers <code>{route}</code>. Every page this site publishes is listed below.
        </p>
      </header>
      <ul className="not-found__routes">
        {SITE.pages.map((page) => (
          <li key={page.id}>
            <a className="button button--ghost button--small" href={href(page.route)}>{page.navLabel}</a>
          </li>
        ))}
      </ul>
      <p>
        <a className="button" href={href(SITE.home.route)}>Back to {SITE.brand.name}</a>
      </p>
    </article>
  );
}
"""


def component_name(page_id):
    """A stable, valid React component name for a page id."""
    parts = [part for part in re.split(r"[^A-Za-z0-9]+", str(page_id)) if part]
    name = "".join(part[:1].upper() + part[1:] for part in parts) or "Page"
    if name[0].isdigit():
        name = "Page" + name
    return name if name.startswith("Page") else "Page" + name


def page_file(page_id):
    return f"frontend/src/pages/{component_name(page_id)}.jsx"


def site_payload(brief):
    """The data module: brand, design tokens, pages and navigation, nothing else."""
    site = brief.get("site") or {}
    brand = brief.get("brand") or {}
    design = brief.get("design") or {}
    return {
        "adapter": APP_VERSION,
        "briefVersion": brief.get("brief_version", ""),
        "briefId": brief.get("brief_id", ""),
        "category": site.get("category", ""),
        "categoryLabel": site.get("category_label", ""),
        "commerce": site.get("category") == "ecommerce",
        "language": site.get("language", "en"),
        "brand": {
            "name": brand.get("name", ""),
            "tagline": brand.get("tagline", ""),
            "description": brand.get("description", ""),
            "monogram": brand.get("monogram", ""),
            "voice": brand.get("voice", ""),
        },
        "design": design,
        "home": {"route": site.get("home_route", "/")},
        "pages": [
            {
                "id": page.get("id", ""),
                "route": page.get("route", ""),
                "navLabel": page.get("nav_label", ""),
                "layout": page.get("layout", ""),
                "title": page.get("title", ""),
                "summary": page.get("summary", ""),
                "sections": list(page.get("sections") or []),
            }
            for page in site.get("pages") or []
        ],
        "nav": list(site.get("nav") or []),
        "docsNav": list(site.get("docs_nav") or []),
        "inspiredBy": site.get("inspired_by") or {},
        "disclaimers": site.get("disclaimers") or {},
    }


def site_source(brief):
    payload = site_payload(brief)
    return (
        site_js_template.replace("__ADAPTER__", APP_VERSION)
        .replace("__SITE__", json.dumps(payload, indent=2, ensure_ascii=False))
        .replace("__HOME__", json.dumps(payload["home"]["route"], ensure_ascii=False))
    )


def app_source(brief):
    pages = brief["site"]["pages"]
    imports = "\n".join(
        f'import {component_name(page["id"])} from "./pages/{component_name(page["id"])}.jsx";'
        for page in pages
    )
    registry = "\n".join(f'  "{page["id"]}": {component_name(page["id"])},' for page in pages)
    return APP_TEMPLATE.replace("__IMPORTS__", imports).replace("__REGISTRY__", registry)


def page_source(page):
    return PAGE_TEMPLATE.replace("__NAME__", component_name(page["id"])).replace(
        "__PAGE_ID__", page["id"]
    )


def index_html(brief):
    site = brief.get("site") or {}
    brand = brief.get("brand") or {}
    design = brief.get("design") or {}
    title = brand.get("name", "Website")
    description = brand.get("description", "")
    theme = (design.get("palette") or {}).get("surface", "#ffffff")
    return f"""<!doctype html>
<html lang="{site.get('language', 'en')}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="{description}" />
    <meta name="theme-color" content="{theme}" />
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


def app_css(brief):
    """The design system as a stylesheet.

    Token values come from the brief, so two sites generated from this renderer share
    an architecture but not a look. Every colour used with text on it is one the
    brief contrast-checked.
    """
    from website_inspired.design import css_variables

    design = brief.get("design") or {}
    breakpoints = (design.get("layout") or {}).get("breakpoints") or {}
    mobile = int(breakpoints.get("mobile") or 640)
    tablet = int(breakpoints.get("tablet") or 960)
    # The mobile breakpoint is a device width, not a design token: a phone panel
    # has to open below the same width everywhere, whatever the reference declared.
    nav_breakpoint = 48
    variables = css_variables(design)
    return (
        variables
        + "\n\n"
        + CSS_TEMPLATE.replace("__MOBILE__", str(mobile))
        .replace("__TABLET__", str(tablet))
        .replace("__NAV__", str(nav_breakpoint))
    )


CSS_TEMPLATE = """*,
*::before,
*::after {
  box-sizing: border-box;
}

html {
  -webkit-text-size-adjust: 100%;
}

body {
  margin: 0;
  background: var(--color-surface);
  color: var(--color-ink);
  font-family: var(--font-body);
  font-size: var(--text-md);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

h1,
h2,
h3 {
  font-family: var(--font-display);
  line-height: 1.12;
  letter-spacing: -0.015em;
  margin: 0;
  text-wrap: balance;
}

p {
  margin: 0;
}

a {
  color: var(--color-accent-text);
  text-decoration-thickness: 1px;
  text-underline-offset: 0.18em;
}

a:hover {
  text-decoration-thickness: 2px;
}

::selection {
  background: var(--color-accent-soft);
}

:focus-visible {
  outline: 3px solid var(--color-accent-text);
  outline-offset: 3px;
  border-radius: var(--radius-sm);
}

img,
svg {
  max-width: 100%;
}

code {
  font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, monospace;
  font-size: 0.92em;
}

.site {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.skip-link {
  position: absolute;
  left: -999px;
  top: 0;
}

.skip-link:focus {
  left: var(--space-md);
  top: var(--space-md);
  z-index: 20;
  padding: var(--space-sm) var(--space-md);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
}

/* ---------------------------------------------------------------- header */
.site-header {
  position: sticky;
  top: 0;
  z-index: 10;
  background: color-mix(in srgb, var(--color-surface) 88%, transparent);
  backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--color-border);
}

.site-header__inner {
  max-width: var(--measure);
  margin: 0 auto;
  padding: var(--space-md) var(--space-lg);
  display: flex;
  align-items: center;
  gap: var(--space-lg);
}

.site-header__progress {
  display: block;
  height: 2px;
  background: linear-gradient(90deg, var(--color-accent), transparent);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  text-decoration: none;
  color: inherit;
  margin-right: auto;
  min-width: 0;
}

.brand__mark {
  display: grid;
  place-items: center;
  width: 2.5rem;
  height: 2.5rem;
  flex: 0 0 auto;
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: var(--color-on-accent);
  font-family: var(--font-display);
  font-size: 0.9rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.brand__mark--footer {
  width: 2rem;
  height: 2rem;
  font-size: 0.75rem;
}

.brand__text {
  display: grid;
  min-width: 0;
}

.brand__name {
  font-family: var(--font-display);
  font-weight: 700;
  font-size: 1.05rem;
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand__tagline {
  font-size: var(--text-xs);
  color: var(--color-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.menu-toggle {
  display: none;
  align-items: center;
  gap: var(--space-sm);
  padding: 0.45rem 0.75rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-pill);
  background: var(--color-surface);
  color: var(--color-ink);
  font: inherit;
  font-size: var(--text-sm);
  cursor: pointer;
}

.menu-toggle__bars {
  display: block;
  width: 1rem;
  height: 2px;
  background: currentColor;
  box-shadow: 0 5px 0 currentColor, 0 -5px 0 currentColor;
}

.site-nav__list {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
  list-style: none;
  margin: 0;
  padding: 0;
}

.nav-link {
  display: inline-block;
  padding: 0.35rem 0;
  color: var(--color-muted);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: 500;
  border-bottom: 2px solid transparent;
}

.nav-link:hover {
  color: var(--color-ink);
}

.nav-link--current {
  color: var(--color-ink);
  border-bottom-color: var(--color-accent);
}

/* ------------------------------------------------------------------ main */
.app-main {
  flex: 1;
  width: 100%;
  max-width: var(--measure);
  margin: 0 auto;
  padding: var(--space-xl) var(--space-lg) var(--space-2xl);
}

.page {
  display: grid;
  gap: var(--space-xl);
}

.page-header {
  display: grid;
  gap: var(--space-sm);
  max-width: var(--reading);
  padding-bottom: var(--space-lg);
  border-bottom: 1px solid var(--color-border);
}

.page-header__eyebrow {
  text-transform: uppercase;
  letter-spacing: 0.14em;
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-accent-text);
}

.page-header__title {
  font-size: clamp(var(--text-2xl), 4vw, var(--text-3xl));
}

.page-header__summary {
  color: var(--color-muted);
  font-size: var(--text-lg);
}

.page__sections {
  display: grid;
  gap: var(--space-2xl);
}

.section {
  display: grid;
  gap: var(--space-lg);
}

.section__header {
  display: grid;
  gap: var(--space-sm);
  max-width: var(--reading);
}

.section__title {
  font-size: clamp(var(--text-xl), 2.6vw, var(--text-2xl));
}

.section__intro {
  color: var(--color-muted);
  font-size: var(--text-lg);
}

/* ------------------------------------------------------------------ hero */
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: var(--space-xl);
  align-items: center;
  padding: var(--space-xl);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  background:
    radial-gradient(120% 140% at 100% 0%, var(--color-accent-soft), transparent 62%),
    linear-gradient(180deg, var(--color-raised), var(--color-surface));
}

.hero__copy {
  display: grid;
  gap: var(--space-md);
  justify-items: start;
}

.hero__eyebrow {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-accent-text);
  text-transform: uppercase;
  letter-spacing: 0.12em;
}

.hero__headline {
  font-size: clamp(var(--text-2xl), 5.2vw, calc(var(--text-3xl) * 1.18));
  max-width: 22ch;
}

.hero__body {
  color: var(--color-muted);
  font-size: var(--text-lg);
  max-width: 46ch;
}

.hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  margin-top: var(--space-sm);
}

.hero__highlights {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm) var(--space-lg);
  margin: var(--space-sm) 0 0;
  padding: 0;
  list-style: none;
}

.hero__highlight {
  position: relative;
  padding-left: 1.15rem;
  font-size: var(--text-sm);
  color: var(--color-muted);
}

.hero__highlight::before {
  content: "";
  position: absolute;
  left: 0;
  top: 0.55em;
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 50%;
  background: var(--color-accent);
}

.hero__art {
  position: relative;
  aspect-ratio: 1 / 1;
  border-radius: var(--radius-lg);
  overflow: hidden;
  border: 1px solid var(--color-border);
  /* Accent tints over the raised surface: the monogram keeps the checked
     accent-text/surface pair, so hero art never becomes an unreadable tile. */
  background:
    radial-gradient(120% 120% at 15% 10%, var(--color-accent-soft), transparent 62%),
    var(--color-sunken);
  display: grid;
  place-items: center;
  isolation: isolate;
}

.hero__art-mark {
  position: relative;
  z-index: 2;
  font-family: var(--font-display);
  font-size: clamp(2.6rem, 7vw, 4.6rem);
  font-weight: 700;
  letter-spacing: -0.03em;
  color: var(--color-accent-text);
}

.hero__art-grid {
  position: absolute;
  inset: 0;
  z-index: 1;
  background-image:
    linear-gradient(to right, color-mix(in srgb, var(--color-accent-text) 16%, transparent) 1px, transparent 1px),
    linear-gradient(to bottom, color-mix(in srgb, var(--color-accent-text) 16%, transparent) 1px, transparent 1px);
  background-size: 2.5rem 2.5rem;
  mask-image: radial-gradient(70% 70% at 50% 50%, #000 20%, transparent 100%);
}

.hero__art-orbit {
  position: absolute;
  z-index: 1;
  border: 1px solid color-mix(in srgb, var(--color-accent-text) 30%, transparent);
  border-radius: 50%;
}

.hero__art-orbit--one {
  inset: 12%;
}

.hero__art-orbit--two {
  inset: 26%;
  border-style: dashed;
}

/* ----------------------------------------------------------------- cards */
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
  gap: var(--space-md);
}

.card {
  display: grid;
  gap: var(--space-sm);
  align-content: start;
  padding: var(--space-lg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-raised);
}

.card__index {
  font-family: var(--font-display);
  font-size: var(--text-sm);
  font-weight: 700;
  color: var(--color-accent-text);
}

.card__title {
  font-size: var(--text-lg);
}

.card__body {
  color: var(--color-muted);
  font-size: var(--text-sm);
}

/* ----------------------------------------------------------------- steps */
.steps {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
  gap: var(--space-md);
  counter-reset: step;
  list-style: none;
  margin: 0;
  padding: 0;
}

.step {
  counter-increment: step;
  display: grid;
  gap: var(--space-sm);
  padding-top: var(--space-md);
  border-top: 2px solid var(--color-accent);
}

.step::before {
  content: "0" counter(step);
  font-family: var(--font-display);
  font-size: var(--text-sm);
  font-weight: 700;
  color: var(--color-accent-text);
}

.step__title {
  font-size: var(--text-lg);
}

.step__body {
  color: var(--color-muted);
  font-size: var(--text-sm);
}

/* ------------------------------------------------------------------- faq */
.faq {
  display: grid;
  gap: var(--space-sm);
  max-width: var(--reading);
}

.faq__item {
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  padding: var(--space-md) var(--space-lg);
  background: var(--color-raised);
}

.faq__question {
  cursor: pointer;
  font-weight: 600;
  list-style: none;
  display: flex;
  justify-content: space-between;
  gap: var(--space-md);
}

.faq__question::-webkit-details-marker {
  display: none;
}

.faq__question::after {
  content: "+";
  font-family: var(--font-display);
  font-size: 1.2rem;
  line-height: 1;
  color: var(--color-accent-text);
}

.faq__item[open] .faq__question::after {
  content: "−";
}

.faq__answer {
  margin-top: var(--space-sm);
  color: var(--color-muted);
}

/* ---------------------------------------------------------------- quotes */
.quotes {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(17rem, 1fr));
  gap: var(--space-md);
}

.quote {
  margin: 0;
  padding: var(--space-lg);
  border-left: 3px solid var(--color-accent);
  background: var(--color-sunken);
  border-radius: 0 var(--radius-md) var(--radius-md) 0;
}

.quote__text {
  margin: 0 0 var(--space-sm);
  font-size: var(--text-lg);
  font-family: var(--font-display);
}

.quote__who {
  font-size: var(--text-sm);
  color: var(--color-muted);
}

.disclaimer {
  font-size: var(--text-xs);
  color: var(--color-muted);
  max-width: var(--reading);
}

/* ------------------------------------------------------------------- cta */
.cta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-lg);
  padding: var(--space-xl);
  border-radius: var(--radius-lg);
  background: var(--color-sunken);
  border: 1px solid var(--color-border);
}

.cta__copy {
  display: grid;
  gap: var(--space-sm);
  max-width: var(--reading);
}

.cta__headline {
  font-size: clamp(var(--text-xl), 3vw, var(--text-2xl));
}

.cta__body {
  color: var(--color-muted);
}

/* ----------------------------------------------------------------- split */
.split {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(0, 0.7fr);
  gap: var(--space-xl);
  align-items: start;
}

.split__main {
  display: grid;
  gap: var(--space-md);
}

.split__body {
  color: var(--color-muted);
}

.split__bullets {
  display: grid;
  gap: var(--space-sm);
  margin: 0;
  padding-left: 1.1rem;
}

.split__aside {
  padding: var(--space-lg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-raised);
}

.split__aside-title {
  font-size: var(--text-lg);
  margin-bottom: var(--space-sm);
}

.split__aside-body {
  color: var(--color-muted);
  font-size: var(--text-sm);
}

/* ----------------------------------------------------------------- stats */
.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr));
  gap: var(--space-md);
  margin: 0;
  padding: var(--space-lg);
  border-radius: var(--radius-lg);
  background: var(--color-raised);
  border: 1px solid var(--color-border);
}

.stat {
  display: grid;
  gap: 0.25rem;
}

.stat__value {
  order: -1;
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(var(--text-xl), 3vw, var(--text-2xl));
  font-weight: 700;
  color: var(--color-accent-text);
}

.stat__label {
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--color-muted);
}

/* -------------------------------------------------------------- controls */
.button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-sm);
  padding: 0.7rem 1.15rem;
  border: 1px solid var(--color-accent);
  border-radius: var(--radius-pill);
  background: var(--color-accent);
  color: var(--color-on-accent);
  font: inherit;
  font-size: var(--text-sm);
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
  transition: transform 120ms ease, filter 120ms ease;
}

.button:hover {
  filter: brightness(1.06);
  transform: translateY(-1px);
}

.button--ghost {
  background: transparent;
  color: var(--color-accent-text);
  border-color: var(--color-border);
}

.button--ghost:hover {
  border-color: var(--color-accent);
}

.button--small {
  padding: 0.45rem 0.85rem;
  font-size: var(--text-xs);
}

.button--inverse {
  background: var(--color-ink);
  border-color: var(--color-ink);
  color: var(--color-surface);
}

.field {
  display: grid;
  gap: 0.35rem;
  min-width: 0;
}

.field__label {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-ink);
}

.field__required {
  font-weight: 400;
  color: var(--color-muted);
}

.field input,
.field select,
.field textarea {
  font: inherit;
  font-size: var(--text-sm);
  padding: 0.55rem 0.7rem;
  color: var(--color-ink);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  min-width: 0;
  width: 100%;
}

.field input[type="search"] {
  background: var(--color-raised);
}

.field select {
  max-width: 100%;
}

.field__error {
  font-size: var(--text-xs);
  color: var(--color-danger);
  font-weight: 600;
}

.field--search {
  min-width: 16rem;
  flex: 1 1 18rem;
}

.field--sort {
  min-width: 11rem;
}

.catalogue-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  gap: var(--space-md);
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
}

.chip {
  padding: 0.35rem 0.8rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-pill);
  background: var(--color-surface);
  color: var(--color-muted);
  font: inherit;
  font-size: var(--text-xs);
  font-weight: 600;
  cursor: pointer;
}

.chip:hover {
  color: var(--color-ink);
  border-color: var(--color-accent);
}

.chip--active {
  background: var(--color-accent-soft);
  border-color: var(--color-accent);
  color: var(--color-ink);
}

.results-line {
  font-size: var(--text-sm);
  color: var(--color-muted);
}

.empty-state {
  display: grid;
  gap: var(--space-sm);
  justify-items: start;
  padding: var(--space-lg);
  border: 1px dashed var(--color-border);
  border-radius: var(--radius-md);
  color: var(--color-muted);
}

/* ------------------------------------------------------------- products */
.product-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(13.5rem, 1fr));
  gap: var(--space-lg);
}

.product {
  display: grid;
  grid-template-rows: auto 1fr;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-sm) var(--space-md);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-raised);
}

.product__body {
  display: grid;
  gap: 0.4rem;
  padding: 0 var(--space-sm);
  align-content: start;
}

.product__shelf {
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--color-accent-text);
  font-weight: 700;
}

.product__title {
  font-size: var(--text-md);
}

.product__author {
  font-size: var(--text-sm);
  color: var(--color-muted);
}

.product__blurb {
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.product__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  font-size: var(--text-sm);
}

.product__price {
  font-weight: 700;
  font-family: var(--font-display);
}

.product__rating {
  color: var(--color-accent-text);
  letter-spacing: 0.08em;
  font-size: var(--text-xs);
}

.cover {
  position: relative;
  aspect-ratio: 4 / 5;
  border-radius: var(--radius-sm);
  overflow: hidden;
  display: grid;
  place-items: center;
  background:
    linear-gradient(160deg, hsl(var(--cover-hue) 46% 90%), hsl(var(--cover-hue) 38% 74%));
}

.cover__rules {
  position: absolute;
  inset: 0.6rem;
  border: 1px solid hsl(var(--cover-hue) 30% 40% / 0.35);
  border-radius: calc(var(--radius-sm) / 2);
}

.cover__initials {
  position: relative;
  font-family: var(--font-display);
  font-size: 1.6rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: hsl(var(--cover-hue) 46% 24%);
}

.bag {
  display: grid;
  gap: var(--space-sm);
  padding: var(--space-lg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-raised);
  max-width: 34rem;
}

.bag__header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-sm);
}

.bag__title {
  font-size: var(--text-lg);
}

.bag__summary {
  font-size: var(--text-sm);
  font-weight: 700;
  color: var(--color-accent-text);
}

.bag__empty,
.bag__note {
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.bag__list {
  display: grid;
  gap: var(--space-sm);
  margin: 0;
  padding: 0;
  list-style: none;
}

.bag__item {
  display: grid;
  grid-template-columns: 1fr auto auto;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-sm);
  padding-bottom: var(--space-sm);
  border-bottom: 1px solid var(--color-border);
}

.bag__qty {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.bag__step {
  width: 1.6rem;
  height: 1.6rem;
  border: 1px solid var(--color-border);
  border-radius: 50%;
  background: var(--color-surface);
  color: var(--color-ink);
  font: inherit;
  line-height: 1;
  cursor: pointer;
}

/* -------------------------------------------------------------- articles */
.featured {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(0, 0.5fr);
  gap: var(--space-lg);
  padding: var(--space-xl);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  background:
    radial-gradient(100% 120% at 0% 0%, var(--color-accent-soft), transparent 60%),
    var(--color-raised);
}

.featured__copy {
  display: grid;
  gap: var(--space-sm);
}

.featured__tag {
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.12em;
  font-weight: 700;
  color: var(--color-accent-text);
}

.featured__title {
  font-size: clamp(var(--text-xl), 3.4vw, var(--text-2xl));
}

.featured__summary {
  color: var(--color-muted);
  font-size: var(--text-lg);
}

.featured__meta,
.featured__sample {
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.featured__side {
  display: grid;
  gap: var(--space-sm);
  align-content: start;
}

.article-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr));
  gap: var(--space-md);
}

.article {
  display: grid;
  gap: var(--space-sm);
  align-content: start;
  padding: var(--space-lg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-raised);
}

.article__head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.35rem;
}

.article__tag {
  font-size: var(--text-xs);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--color-accent-text);
}

.article__meta {
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.article__title {
  font-size: var(--text-lg);
}

.article__summary {
  color: var(--color-muted);
  font-size: var(--text-sm);
}

.save {
  justify-self: start;
  margin-top: var(--space-sm);
  padding: 0.3rem 0.7rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--color-muted);
  font: inherit;
  font-size: var(--text-xs);
  font-weight: 600;
  cursor: pointer;
}

.save--active {
  background: var(--color-accent-soft);
  border-color: var(--color-accent);
  color: var(--color-ink);
}

.reading-list {
  display: grid;
  gap: var(--space-sm);
  padding: var(--space-lg);
  border: 1px dashed var(--color-border);
  border-radius: var(--radius-md);
  max-width: 34rem;
}

.reading-list__summary {
  font-size: var(--text-sm);
  font-weight: 700;
  color: var(--color-accent-text);
}

.reading-list__items {
  display: grid;
  gap: 0.3rem;
  margin: 0;
  padding-left: 1.1rem;
  font-size: var(--text-sm);
}

.reading-list__empty {
  font-size: var(--text-xs);
  color: var(--color-muted);
}

/* --------------------------------------------------------------- modules */
.modules {
  display: grid;
  gap: var(--space-sm);
  margin: 0;
  padding: 0;
  list-style: none;
}

.module {
  display: grid;
  gap: var(--space-sm);
  padding: var(--space-md) var(--space-lg);
  border: 1px solid var(--color-border);
  border-left: 3px solid var(--color-accent);
  border-radius: 0 var(--radius-md) var(--radius-md) 0;
  background: var(--color-raised);
}

.module__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-sm);
  justify-content: space-between;
}

.module__name {
  font-size: var(--text-sm);
  font-weight: 600;
  overflow-wrap: anywhere;
}

.module__summary {
  color: var(--color-muted);
  font-size: var(--text-sm);
}

.badge {
  padding: 0.14rem 0.5rem;
  border-radius: var(--radius-pill);
  background: var(--color-accent-soft);
  color: var(--color-ink);
  font-size: var(--text-xs);
  font-weight: 600;
  white-space: nowrap;
}

/* -------------------------------------------------------------- releases */
.releases {
  display: grid;
  gap: var(--space-md);
  margin: 0;
  padding: 0;
  list-style: none;
}

.release {
  display: grid;
  gap: var(--space-sm);
  padding-left: var(--space-lg);
  border-left: 2px solid var(--color-border);
}

.release__head {
  display: flex;
  align-items: baseline;
  gap: var(--space-md);
}

.release__version {
  font-family: var(--font-display);
  font-size: var(--text-lg);
  font-weight: 700;
}

.release__date {
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.release__notes {
  display: grid;
  gap: 0.3rem;
  margin: 0;
  padding-left: 1.1rem;
  color: var(--color-muted);
  font-size: var(--text-sm);
}

/* --------------------------------------------------------------- contact */
.contact-form {
  display: grid;
  gap: var(--space-md);
  max-width: 34rem;
  padding: var(--space-lg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-raised);
}

.form-note {
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.form-success {
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-sm);
  background: color-mix(in srgb, var(--color-success) 12%, transparent);
  border: 1px solid color-mix(in srgb, var(--color-success) 40%, transparent);
  color: var(--color-ink);
  font-size: var(--text-sm);
}

.newsletter {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: var(--space-xl);
  padding: var(--space-xl);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  background: var(--color-sunken);
}

.newsletter__copy {
  display: grid;
  gap: var(--space-sm);
  align-content: start;
}

.newsletter__form {
  display: grid;
  gap: var(--space-sm);
  align-content: start;
}

/* ------------------------------------------------------------ not found */
.not-found__routes {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  list-style: none;
  margin: 0;
  padding: 0;
}

/* ---------------------------------------------------------------- footer */
/* Documentation shell */
.page--docs {
  display: grid;
  grid-template-columns: minmax(180px, 240px) minmax(0, 1fr);
  gap: var(--space-xl);
  max-width: var(--measure);
  margin: 0 auto;
  padding: var(--space-xl) var(--space-lg) var(--space-2xl);
  align-items: start;
}

.docs-nav {
  position: sticky;
  top: var(--space-lg);
  border-right: 1px solid var(--color-border);
  padding-right: var(--space-lg);
}

.docs-nav__home {
  display: inline-block;
  font-family: var(--font-display);
  font-weight: 700;
  color: var(--color-ink);
  text-decoration: none;
  margin-bottom: var(--space-lg);
}

.docs-nav__group + .docs-nav__group {
  margin-top: var(--space-lg);
}

.docs-nav__label {
  margin: 0 0 var(--space-xs);
  font-size: var(--text-xs);
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--color-muted);
}

.docs-nav__list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 2px;
}

.docs-nav__link {
  display: block;
  padding: 6px 10px;
  border-left: 2px solid transparent;
  color: var(--color-ink);
  text-decoration: none;
  font-size: var(--text-sm);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
}

.docs-nav__link:hover {
  background: var(--color-sunken);
}

.docs-nav__link--active {
  border-left-color: var(--color-accent);
  background: var(--color-accent-soft);
  font-weight: 600;
}

.page__body {
  min-width: 0;
}

/* Article body and documentation prose */
.article-body {
  max-width: var(--reading);
}

.article-body__tag {
  margin: 0 0 var(--space-xs);
  color: var(--color-accent-text);
  font-size: var(--text-xs);
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.article-body__title {
  margin: 0 0 var(--space-sm);
  font-family: var(--font-display);
  font-size: var(--text-3xl);
  line-height: 1.12;
}

.article-body__dek {
  margin: 0 0 var(--space-sm);
  font-size: var(--text-lg);
  color: var(--color-muted);
}

.article-body__meta {
  margin: 0 0 var(--space-xs);
  font-size: var(--text-sm);
  font-weight: 600;
}

.article-body__sample {
  margin: 0 0 var(--space-lg);
  padding: var(--space-xs) var(--space-sm);
  border-left: 3px solid var(--color-accent);
  background: var(--color-accent-soft);
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.article-body__paragraph {
  margin: 0 0 var(--space-md);
  font-size: var(--text-lg);
  line-height: 1.7;
}

.article-body__heading {
  margin: var(--space-xl) 0 var(--space-sm);
  font-family: var(--font-display);
  font-size: var(--text-2xl);
}

.article-body__subheading {
  margin: var(--space-lg) 0 var(--space-xs);
  font-size: var(--text-xl);
}

.article-body__quote {
  margin: var(--space-lg) 0;
  padding: var(--space-sm) var(--space-lg);
  border-left: 4px solid var(--color-accent);
  background: var(--color-raised);
}

.article-body__quote p {
  margin: 0 0 var(--space-xs);
  font-family: var(--font-display);
  font-size: var(--text-xl);
  line-height: 1.4;
}

.article-body__quote cite {
  font-size: var(--text-sm);
  color: var(--color-muted);
  font-style: normal;
}

.article-body__list {
  margin: 0 0 var(--space-md);
  padding-left: var(--space-lg);
  display: grid;
  gap: var(--space-xs);
}

.article-body__related {
  margin-top: var(--space-2xl);
  padding-top: var(--space-lg);
  border-top: 1px solid var(--color-border);
}

.article-body__related h2 {
  margin: 0 0 var(--space-sm);
  font-size: var(--text-lg);
}

.article-body__related ul {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: var(--space-sm);
}

.article-body__related li {
  display: flex;
  justify-content: space-between;
  gap: var(--space-sm);
  font-size: var(--text-sm);
}

.article-body__related span {
  color: var(--color-muted);
}

/* Code blocks */
.code-block {
  margin: var(--space-lg) 0;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-sunken);
  overflow: hidden;
}

.code-block__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px var(--space-sm);
  border-bottom: 1px solid var(--color-border);
}

.code-block__caption {
  margin: 0;
  font-size: var(--text-xs);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--color-muted);
}

.code-block__copy {
  border: 1px solid var(--color-border);
  background: var(--color-raised);
  color: var(--color-ink);
  border-radius: var(--radius-sm);
  font: inherit;
  font-size: var(--text-xs);
  padding: 4px 10px;
  cursor: pointer;
}

.code-block__pre {
  margin: 0;
  padding: var(--space-sm);
  overflow-x: auto;
  font-size: var(--text-sm);
  line-height: 1.6;
}

.code-block__title {
  margin: var(--space-sm) var(--space-sm) 0;
  font-weight: 600;
}

.code-block__note {
  padding: 0 var(--space-sm) var(--space-sm);
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.code-block--compact {
  margin: var(--space-md) 0;
}

/* Pager, topics, article links */
.pager {
  display: flex;
  justify-content: space-between;
  gap: var(--space-md);
  margin-top: var(--space-2xl);
  padding-top: var(--space-lg);
  border-top: 1px solid var(--color-border);
}

.pager__link {
  display: grid;
  gap: 2px;
  max-width: 45%;
  text-decoration: none;
  color: var(--color-ink);
}

.pager__link--next {
  margin-left: auto;
  text-align: right;
}

.pager__label {
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--color-muted);
}

.pager__title {
  font-weight: 600;
}

.topic-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-md);
}

.topic-card {
  display: grid;
  gap: var(--space-xs);
  padding: var(--space-lg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-raised);
  color: var(--color-ink);
  text-decoration: none;
}

.topic-card:hover {
  border-color: var(--color-accent);
}

.topic-card__count {
  margin: 0;
  font-size: var(--text-xs);
  color: var(--color-accent-text);
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.topic-card__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-xl);
}

.topic-card__blurb {
  margin: 0;
  color: var(--color-muted);
  font-size: var(--text-sm);
}

.article__title a {
  color: inherit;
  text-decoration: none;
}

.article__title a:hover {
  text-decoration: underline;
}

@media (max-width: 900px) {
  .page--docs {
    grid-template-columns: minmax(0, 1fr);
    padding-top: var(--space-lg);
  }

  .docs-nav {
    position: static;
    border-right: 0;
    border-bottom: 1px solid var(--color-border);
    padding: 0 0 var(--space-md);
    margin-bottom: var(--space-lg);
  }
}

.site-footer {
  border-top: 1px solid var(--color-border);
  background: var(--color-raised);
  margin-top: var(--space-2xl);
}

.site-footer__inner {
  max-width: var(--measure);
  margin: 0 auto;
  padding: var(--space-2xl) var(--space-lg);
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.6fr) minmax(0, 1.2fr);
  gap: var(--space-xl);
}

.site-footer__brand {
  display: grid;
  gap: var(--space-sm);
  justify-items: start;
}

.site-footer__name {
  font-family: var(--font-display);
  font-weight: 700;
}

.site-footer__blurb {
  color: var(--color-muted);
  font-size: var(--text-sm);
  max-width: 30ch;
}

.site-footer__list {
  display: grid;
  gap: 0.35rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.footer-link {
  font-size: var(--text-sm);
  color: var(--color-muted);
  text-decoration: none;
}

.footer-link:hover {
  color: var(--color-ink);
  text-decoration: underline;
}

.site-footer__notes {
  display: grid;
  gap: var(--space-sm);
  color: var(--color-muted);
  font-size: var(--text-xs);
}

.site-footer__fine {
  color: var(--color-muted);
  font-size: var(--text-xs);
  opacity: 0.85;
}

@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
    animation: none !important;
    scroll-behavior: auto !important;
  }
}

/* Storefront surfaces ------------------------------------------------------ */
.hero__lookbook {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.7rem;
  align-items: center;
  padding: 1rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  background: linear-gradient(160deg, var(--color-raised), var(--color-sunken));
}

.hero__lookbook-card {
  display: grid;
  gap: 0.45rem;
  color: inherit;
  text-decoration: none;
  transform: rotate(-1.4deg);
}

.hero__lookbook-card--1 { transform: translateY(-0.6rem) rotate(0.8deg); }
.hero__lookbook-card--2 { transform: rotate(1.8deg); }
.hero__lookbook-card:hover { transform: translateY(-0.35rem) rotate(0deg); }

.hero__lookbook-name {
  font-size: 0.68rem;
  line-height: 1.25;
  color: var(--color-muted);
  font-weight: 600;
}

.header-bag {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.45rem 0.8rem;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  color: var(--color-ink);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: 600;
}

.header-bag:hover { border-color: var(--color-accent); }

.header-bag__count {
  min-width: 1.35rem;
  height: 1.35rem;
  display: inline-grid;
  place-items: center;
  padding: 0 0.25rem;
  border-radius: 999px;
  background: var(--color-accent);
  color: var(--color-on-accent);
  font-size: 0.68rem;
}

.cover {
  position: relative;
  aspect-ratio: 4 / 5;
  border-radius: var(--radius-sm);
  overflow: hidden;
  isolation: isolate;
  background: linear-gradient(155deg, hsl(var(--cover-hue) 62% 93%), hsl(var(--cover-hue) 45% 80%));
  border: 1px solid hsl(var(--cover-hue) 28% 76% / 0.7);
}

.cover--large { aspect-ratio: 1 / 1; }

.cover__wash {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at 28% 18%, hsl(var(--cover-hue) 90% 97% / 0.9), transparent 52%);
}

.cover__shape, .cover__stitch, .cover__label { position: absolute; }

.cover__stitch {
  inset: 0.55rem;
  border: 1px dashed hsl(var(--cover-hue) 35% 42% / 0.34);
  border-radius: calc(var(--radius-sm) / 1.7);
}

.cover__label {
  left: 0.8rem;
  right: 0.8rem;
  bottom: 0.75rem;
  font-size: 0.58rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: hsl(var(--cover-hue) 48% 24%);
  line-height: 1.3;
}

.cover--doll .cover__shape--a {
  width: 38%; aspect-ratio: 1; border-radius: 50%; left: 31%; top: 24%;
  background: hsl(var(--cover-hue) 55% 92%);
  box-shadow: 0 0 0 2px hsl(var(--cover-hue) 45% 30% / 0.28);
}
.cover--doll .cover__shape--a::after {
  content: ""; position: absolute; left: 28%; right: 28%; top: 38%; height: 38%;
  border-radius: 0 0 46% 46%; background: hsl(var(--cover-hue) 45% 32%);
}
.cover--doll .cover__shape--b, .cover--doll .cover__shape--c {
  width: 17%; aspect-ratio: 1; border-radius: 50%; top: 28%; background: hsl(var(--cover-hue) 50% 34%);
}
.cover--doll .cover__shape--b { left: 17%; }
.cover--doll .cover__shape--c { right: 17%; }

.cover--box .cover__shape--a {
  width: 58%; height: 43%; left: 21%; bottom: 22%; border-radius: 0.35rem;
  background: hsl(var(--cover-hue) 45% 86%);
  box-shadow: 0 -0.55rem 0 -0.08rem hsl(var(--cover-hue) 45% 74%);
}
.cover--box .cover__shape--b { width: 8%; height: 43%; left: 46%; bottom: 22%; background: hsl(var(--cover-hue) 58% 42% / 0.9); }
.cover--box .cover__shape--c { width: 30%; height: 10%; left: 35%; bottom: 48%; background: hsl(var(--cover-hue) 58% 42% / 0.9); }

.cover--dress .cover__shape--a {
  width: 38%; aspect-ratio: 1 / 0.75; left: 31%; top: 25%; border-radius: 45% 45% 8% 8%;
  background: hsl(var(--cover-hue) 45% 90%);
}
.cover--dress .cover__shape--b {
  width: 62%; aspect-ratio: 1 / 0.9; left: 19%; bottom: 18%;
  clip-path: polygon(32% 0, 68% 0, 100% 100%, 0 100%); background: hsl(var(--cover-hue) 52% 52% / 0.85);
}
.cover--dress .cover__shape--c { width: 54%; height: 2px; left: 23%; top: 39%; background: hsl(var(--cover-hue) 50% 30% / 0.55); }

.cover--star .cover__shape--a {
  width: 34%; aspect-ratio: 1; left: 33%; top: 28%; background: hsl(var(--cover-hue) 72% 99% / 0.9);
  clip-path: polygon(50% 0, 61% 35%, 98% 35%, 68% 57%, 79% 94%, 50% 71%, 21% 94%, 32% 57%, 2% 35%, 39% 35%);
}
.cover--star .cover__shape--b, .cover--star .cover__shape--c {
  width: 10%; aspect-ratio: 1; border-radius: 50%; background: hsl(var(--cover-hue) 55% 40%);
}
.cover--star .cover__shape--b { left: 20%; top: 22%; }
.cover--star .cover__shape--c { right: 18%; bottom: 30%; }

.cover--book .cover__shape--a {
  inset: 8% 12% 8% 18%; background: hsl(var(--cover-hue) 55% 94%);
  border-left: 0.45rem solid hsl(var(--cover-hue) 55% 42%);
}
.cover--book .cover__shape--b { width: 52%; height: 2px; left: 28%; top: 42%; background: hsl(var(--cover-hue) 40% 40% / 0.55); }
.cover--book .cover__shape--c { width: 34%; height: 2px; left: 28%; top: 48%; background: hsl(var(--cover-hue) 40% 40% / 0.35); }

.product__art-link { display: block; text-decoration: none; }

.product__title a { color: inherit; text-decoration: none; }
.product__title a:hover { color: var(--color-accent-text); }

.collection-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-md);
}

.collection-card {
  display: grid;
  grid-template-rows: 11rem auto;
  --card-hue: 330;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--color-raised);
  color: inherit;
  text-decoration: none;
}

.collection-card:hover { border-color: var(--color-accent); }

.collection-card__art {
  position: relative;
  overflow: hidden;
  background: linear-gradient(145deg, hsl(var(--card-hue) 55% 95%), hsl(var(--card-hue) 40% 88%));
}

.collection-card--dolls { --card-hue: 330; }
.collection-card--wardrobe { --card-hue: 155; }
.collection-card--keepsake-boxes { --card-hue: 38; }

.collection-card__orb {
  position: absolute;
  width: 11rem;
  aspect-ratio: 1;
  border-radius: 50%;
  left: 50%;
  top: 55%;
  transform: translate(-50%, -50%);
  background: radial-gradient(circle at 35% 30%, hsl(var(--card-hue) 70% 97%), hsl(var(--card-hue) 45% 68%));
  opacity: 0.85;
}

.collection-card__line {
  position: absolute;
  inset: 18% 22%;
  border: 1px solid var(--color-accent-text);
  border-color: hsl(var(--card-hue) 40% 32%);
  border-radius: 45% 45% 8% 8%;
  opacity: 0.45;
}

.collection-card--dolls .collection-card__orb { border-radius: 50% 50% 44% 44%; }
.collection-card--wardrobe .collection-card__orb { border-radius: 8% 8% 42% 42%; }
.collection-card--keepsake-boxes .collection-card__orb { border-radius: 0.6rem; }

.collection-card__body { display: grid; gap: 0.45rem; padding: var(--space-md); align-content: start; }
.collection-card__index { font-size: var(--text-xs); letter-spacing: 0.16em; color: var(--color-accent-text); font-weight: 700; }
.collection-card__title { font-family: var(--font-display); font-size: var(--text-lg); font-weight: 700; }
.collection-card__blurb { color: var(--color-muted); font-size: var(--text-sm); }
.collection-card__link { margin-top: 0.3rem; font-weight: 700; font-size: var(--text-sm); color: var(--color-accent-text); }

.breadcrumb { display: flex; flex-wrap: wrap; gap: 0.45rem; font-size: var(--text-sm); color: var(--color-muted); margin-bottom: var(--space-lg); }
.breadcrumb a { color: var(--color-muted); }

.product-detail__grid {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: clamp(1.5rem, 5vw, 4rem);
  align-items: start;
}

.product-detail__gallery { display: grid; gap: var(--space-sm); }
.product-detail__art-note { font-size: var(--text-xs); color: var(--color-muted); max-width: 34rem; }
.product-detail__info { display: grid; gap: var(--space-sm); align-content: start; }
.product-detail__eyebrow { text-transform: uppercase; letter-spacing: 0.14em; font-size: var(--text-xs); color: var(--color-accent-text); font-weight: 700; }
.product-detail__title { font-size: clamp(var(--text-xl), 5vw, var(--text-2xl)); }
.product-detail__maker { color: var(--color-muted); font-size: var(--text-sm); }
.product-detail__price { font-family: var(--font-display); font-size: var(--text-lg); font-weight: 700; }
.product-detail__blurb { font-size: var(--text-md); max-width: 38rem; }
.product-detail__details { margin: 0; padding-left: 1.1rem; display: grid; gap: 0.35rem; color: var(--color-muted); font-size: var(--text-sm); }
.product-detail__buy { display: flex; flex-wrap: wrap; gap: var(--space-sm); align-items: center; margin-top: var(--space-xs); }
.product-detail__added { font-size: var(--text-sm); color: var(--color-accent-text); font-weight: 600; }
.product-detail__note { font-size: var(--text-xs); color: var(--color-muted); }

.quantity { display: inline-flex; align-items: center; border: 1px solid var(--color-border); border-radius: 999px; overflow: hidden; }
.quantity button { width: 2.5rem; height: 2.9rem; border: 0; background: transparent; color: var(--color-ink); font-size: 1.1rem; cursor: pointer; }
.quantity span { min-width: 2rem; text-align: center; font-weight: 700; }
.button--large { padding: 0.9rem 1.6rem; }

.product-detail__related { margin-top: var(--space-2xl); display: grid; gap: var(--space-lg); }

@media (max-width: __TABLET__px) {
  .hero {
    grid-template-columns: minmax(0, 1fr);
  }

  .hero__art {
    aspect-ratio: 16 / 9;
  }

  .split,
  .featured,
  .newsletter {
    grid-template-columns: minmax(0, 1fr);
  }

  .site-footer__inner {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--space-lg);
  }
}

@media (max-width: __NAV__rem) {
  .menu-toggle {
    display: inline-flex;
  }

  .site-nav {
    width: 100%;
  }

  .site-nav__list {
    display: none;
    flex-direction: column;
    align-items: stretch;
    gap: 0;
    padding: var(--space-sm) 0 var(--space-md);
    border-top: 1px solid var(--color-border);
  }

  .site-nav__list--open {
    display: flex;
  }

  .site-nav__item {
    border-bottom: 1px solid var(--color-border);
  }

  .nav-link {
    display: block;
    padding: 0.7rem 0;
    font-size: var(--text-md);
  }

  .nav-link--current {
    border-bottom-color: transparent;
    padding-left: 0.6rem;
    box-shadow: inset 3px 0 0 0 var(--color-accent);
  }

  .site-header__inner {
    flex-wrap: wrap;
    gap: var(--space-sm);
    padding: var(--space-sm) var(--space-lg);
  }
}

@media (max-width: __MOBILE__px) {
  .app-main {
    padding: var(--space-lg) var(--space-md) var(--space-xl);
  }

  .hero,
  .cta,
  .newsletter,
  .featured {
    padding: var(--space-lg) var(--space-md);
  }

  .hero__headline {
    font-size: clamp(var(--text-xl), 8vw, var(--text-2xl));
  }

  .product-grid {
    grid-template-columns: repeat(auto-fill, minmax(11.5rem, 1fr));
    gap: var(--space-md);
  }

  .brand__tagline {
    display: none;
  }

  .site-footer__inner {
    padding: var(--space-xl) var(--space-md);
  }

  .bag__item {
    grid-template-columns: 1fr auto;
  }

  .bag__line {
    grid-column: 1 / -1;
    color: var(--color-muted);
  }

  .product-detail__grid {
    grid-template-columns: 1fr;
  }

  .collection-grid {
    grid-template-columns: 1fr;
  }

  .hero__lookbook {
    gap: 0.4rem;
    padding: 0.55rem;
  }

  .hero__lookbook-name {
    display: none;
  }

  .collection-card {
    grid-template-columns: 7.5rem 1fr;
    grid-template-rows: auto;
  }

  .collection-card__art {
    min-height: 9rem;
  }

  .product-detail__related {
    margin-top: var(--space-xl);
  }

  .header-bag__label {
    display: none;
  }
}
"""


def frontend_files(brief):
    """Every application file this brief generates, by workspace-relative path."""
    pages = brief["site"]["pages"]
    files = {
        "frontend/index.html": index_html(brief),
        "frontend/src/main.jsx": main_source(),
        "frontend/src/App.jsx": app_source(brief),
        "frontend/src/App.css": app_css(brief),
        "frontend/src/site.js": site_source(brief),
        "frontend/src/router.js": ROUTER_JS,
        "frontend/src/search.js": SEARCH_JS,
        "frontend/src/components/SiteHeader.jsx": HEADER_TEMPLATE,
        "frontend/src/components/SiteFooter.jsx": FOOTER_TEMPLATE,
        "frontend/src/components/PageLayout.jsx": PAGE_LAYOUT_TEMPLATE,
        "frontend/src/components/Section.jsx": SECTION_TEMPLATE,
        "frontend/src/components/Hero.jsx": HERO_TEMPLATE,
        "frontend/src/components/Features.jsx": FEATURES_TEMPLATE,
        "frontend/src/components/Steps.jsx": STEPS_TEMPLATE,
        "frontend/src/components/Faq.jsx": FAQ_TEMPLATE,
        "frontend/src/components/Quotes.jsx": QUOTES_TEMPLATE,
        "frontend/src/components/CallToAction.jsx": CTA_TEMPLATE,
        "frontend/src/components/Split.jsx": SPLIT_TEMPLATE,
        "frontend/src/components/Stats.jsx": STATS_TEMPLATE,
        "frontend/src/components/Cover.jsx": COVER_TEMPLATE,
        "frontend/src/components/Products.jsx": PRODUCTS_TEMPLATE,
        "frontend/src/components/ProductDetail.jsx": PRODUCT_DETAIL_TEMPLATE,
        "frontend/src/components/Collections.jsx": COLLECTIONS_TEMPLATE,
        "frontend/src/components/BagContext.jsx": BAG_CONTEXT_TEMPLATE,
        "frontend/src/components/Articles.jsx": ARTICLES_TEMPLATE,
        "frontend/src/components/Modules.jsx": MODULES_TEMPLATE,
        "frontend/src/components/Releases.jsx": RELEASES_TEMPLATE,
        "frontend/src/components/ContactForm.jsx": CONTACT_TEMPLATE,
        "frontend/src/components/Newsletter.jsx": NEWSLETTER_TEMPLATE,
        "frontend/src/components/DocsNav.jsx": DOCS_NAV_TEMPLATE,
        "frontend/src/components/Article.jsx": ARTICLE_TEMPLATE,
        "frontend/src/components/Topics.jsx": TOPICS_TEMPLATE,
        "frontend/src/components/CodeBlock.jsx": CODE_TEMPLATE,
        "frontend/src/components/Pager.jsx": PAGER_TEMPLATE,
        "frontend/src/pages/NotFoundPage.jsx": NOT_FOUND_TEMPLATE,
    }
    for page in pages:
        files[page_file(page["id"])] = page_source(page)
    return files


def route_map(brief):
    return {page["route"]: page["id"] for page in brief["site"]["pages"]}
