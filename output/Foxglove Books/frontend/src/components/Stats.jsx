export default function Stats({ section }) {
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
