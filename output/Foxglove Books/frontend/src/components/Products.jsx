import { useMemo, useState } from "react";
import { matches } from "../search.js";
import Cover from "./Cover.jsx";
import { SITE } from "../site.js";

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
  const [bag, setBag] = useState([]);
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

  const count = bag.reduce((total, entry) => total + entry.count, 0);
  const total = bag.reduce((sum, entry) => sum + entry.price * entry.count, 0);

  function addToBag(item) {
    setBag((current) => {
      const existing = current.find((entry) => entry.id === item.id);
      if (existing) {
        return current.map((entry) =>
          entry.id === item.id ? { ...entry, count: entry.count + 1 } : entry
        );
      }
      return [...current, { id: item.id, name: item.name, price: item.price, count: 1 }];
    });
  }

  function step(itemId, delta) {
    setBag((current) =>
      current
        .map((entry) => (entry.id === itemId ? { ...entry, count: entry.count + delta } : entry))
        .filter((entry) => entry.count > 0)
    );
  }

  function reset() {
    setQuery("");
    setShelf("");
    setSort("curated");
  }

  return (
    <section className="section section--products" data-section-kind="products">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        {section.intro ? <p className="section__intro">{section.intro}</p> : null}
      </header>

      <div className="catalogue-tools">
        {section.search_label ? (
          <label className="field field--search">
            <span className="field__label">{section.search_label}</span>
            <input
              type="search"
              value={query}
              data-search="products"
              placeholder="Try a title, an author or a shelf"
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
              All shelves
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
        {results.length} of {(section.items || []).length} titles
        {shelf ? " on " + shelf : ""}
        {query ? " matching “" + query + "”" : ""}
      </p>

      {results.length === 0 ? (
        <div className="empty-state" data-empty-state="products">
          <p>Nothing on this shelf matches that search.</p>
          <button type="button" className="button button--ghost" onClick={reset}>Clear the search</button>
        </div>
      ) : (
        <div className="product-grid" data-product-count={results.length}>
          {results.map((item) => (
            <article className="product" key={item.id} data-product-id={item.id} data-product-shelf={item.category}>
              <Cover label={item.name} seed={item.id} />
              <div className="product__body">
                <p className="product__shelf">{item.category}</p>
                <h3 className="product__title">{item.name}</h3>
                <p className="product__author">{item.author}</p>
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
        <aside className="bag" aria-label="Bag">
          <div className="bag__header">
            <h3 className="bag__title">Your bag</h3>
            <p className="bag__summary" data-bag-count={count}>
              {count === 0 ? "Empty" : count + (count === 1 ? " item" : " items") + " · " + currency + total.toFixed(2)}
            </p>
          </div>
          {count === 0 ? (
            <p className="bag__empty">Titles you add appear here. Nothing is ordered and nothing is charged.</p>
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
              <button type="button" className="button button--ghost button--small" data-bag-clear="true" onClick={() => setBag([])}>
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
