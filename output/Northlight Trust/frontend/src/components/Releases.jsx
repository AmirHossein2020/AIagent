export default function Releases({ section }) {
  return (
    <section className="section section--releases" data-section-kind="releases">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
      </header>
      <ol className="releases" data-release-count={section.items.length}>
        {section.items.map((item) => (
          <li className="release" key={item.version} data-release={item.version}>
            <div className="release__head">
              <span className="release__version">{item.version}</span>
              <time className="release__date">{item.date}</time>
            </div>
            <ul className="release__notes">
              {item.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </section>
  );
}
