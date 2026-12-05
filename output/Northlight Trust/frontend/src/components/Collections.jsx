import { href } from "../router.js";

export default function Collections({ section }) {
  return (
    <section className="section section--collections" data-section-kind="collections">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        {section.intro ? <p className="section__intro">{section.intro}</p> : null}
      </header>
      <div className="collection-grid">
        {(section.items || []).map((item, index) => (
          <a
            className={"collection-card collection-card--" + (item.art || "default")}
            href={href(item.route)}
            key={item.route}
            data-collection={item.art || index}
          >
            <span className="collection-card__art" aria-hidden="true">
              <span className="collection-card__orb" />
              <span className="collection-card__line" />
            </span>
            <span className="collection-card__body">
              <span className="collection-card__index">{String(index + 1).padStart(2, "0")}</span>
              <span className="collection-card__title">{item.label}</span>
              <span className="collection-card__blurb">{item.blurb}</span>
              <span className="collection-card__link">Explore →</span>
            </span>
          </a>
        ))}
      </div>
    </section>
  );
}
