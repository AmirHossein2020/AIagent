import { href } from "../router.js";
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
