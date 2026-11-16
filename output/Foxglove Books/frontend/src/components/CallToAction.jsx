import { href } from "../router.js";

export default function CallToAction({ section }) {
  return (
    <section className="cta" data-section-kind="cta">
      <div className="cta__copy">
        <h2 className="cta__headline">{section.headline}</h2>
        <p className="cta__body">{section.body}</p>
      </div>
      {section.cta ? (
        <a className="button button--inverse" href={href(section.cta.route)}>{section.cta.label}</a>
      ) : null}
    </section>
  );
}
