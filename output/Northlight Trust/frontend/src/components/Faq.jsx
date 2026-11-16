export default function Faq({ section }) {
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
