import { href } from "../router.js";
import { SITE } from "../site.js";
import Cover from "./Cover.jsx";

export default function Hero({ section, index }) {
  const Heading = index === 0 ? "h1" : "h2";
  return (
    <section className="hero" data-section-kind="hero">
      <div className="hero__copy">
        <p className="hero__eyebrow">{section.eyebrow}</p>
        <Heading className="hero__headline">{section.headline}</Heading>
        <p className="hero__body">{section.body}</p>
        <div className="hero__actions">
          {section.primary ? (
            <a className="button" href={href(section.primary.route)}>{section.primary.label}</a>
          ) : null}
          {section.secondary ? (
            <a className="button button--ghost" href={href(section.secondary.route)}>{section.secondary.label}</a>
          ) : null}
        </div>
        {section.highlights && section.highlights.length ? (
          <ul className="hero__highlights">
            {section.highlights.map((item) => (
              <li key={item} className="hero__highlight">{item}</li>
            ))}
          </ul>
        ) : null}
      </div>
      {section.lookbook && section.lookbook.length ? (
        <div className="hero__lookbook" aria-label="A few pieces from the collection">
          {section.lookbook.map((item, index) => (
            <a className={"hero__lookbook-card hero__lookbook-card--" + index} href={href(item.route)} key={item.id}>
              <Cover label={item.name} seed={item.id} motif={item.motif} />
              <span className="hero__lookbook-name">{item.name}</span>
            </a>
          ))}
        </div>
      ) : (
        <div className="hero__art" aria-hidden="true">
          <span className="hero__art-mark">{SITE.brand.monogram}</span>
          <span className="hero__art-orbit hero__art-orbit--one" />
          <span className="hero__art-orbit hero__art-orbit--two" />
          <span className="hero__art-grid" />
        </div>
      )}
    </section>
  );
}
