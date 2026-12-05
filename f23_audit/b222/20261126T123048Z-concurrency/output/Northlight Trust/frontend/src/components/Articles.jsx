import { useMemo, useState } from "react";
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
