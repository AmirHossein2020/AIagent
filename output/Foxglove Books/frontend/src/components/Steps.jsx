export default function Steps({ section }) {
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
