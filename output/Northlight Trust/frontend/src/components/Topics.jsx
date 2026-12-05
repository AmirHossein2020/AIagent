import { href } from "../router.js";

export default function Topics({ section }) {
  return (
    <section className="section section--topics" data-section-kind="topics">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        {section.intro ? <p className="section__intro">{section.intro}</p> : null}
      </header>
      <div className="topic-grid">
        {section.items.map((item) => (
          <a className="topic-card" key={item.route} href={href(item.route)} data-topic-link={item.route}>
            <p className="topic-card__count">{item.count} {item.count === 1 ? "story" : "stories"}</p>
            <h3 className="topic-card__title">{item.label}</h3>
            <p className="topic-card__blurb">{item.blurb}</p>
          </a>
        ))}
      </div>
    </section>
  );
}
