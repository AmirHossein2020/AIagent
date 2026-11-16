export default function Split({ section }) {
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
