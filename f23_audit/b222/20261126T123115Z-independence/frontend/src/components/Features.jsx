export default function Features({ section }) {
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
