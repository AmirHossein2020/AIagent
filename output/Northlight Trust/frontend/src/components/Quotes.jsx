export default function Quotes({ section }) {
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
