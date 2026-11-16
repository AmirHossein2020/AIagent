import { href } from "../router.js";
import { SITE } from "../site.js";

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
      <div className="hero__art" aria-hidden="true">
        <span className="hero__art-mark">{SITE.brand.monogram}</span>
        <span className="hero__art-orbit hero__art-orbit--one" />
        <span className="hero__art-orbit hero__art-orbit--two" />
        <span className="hero__art-grid" />
      </div>
    </section>
  );
}
