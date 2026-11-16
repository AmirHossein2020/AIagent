import { useMemo, useState } from "react";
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
