import { href } from "../router.js";

export default function Pager({ section }) {
  if (!section.prev && !section.next) {
    return null;
  }
  return (
    <nav className="pager" aria-label="Previous and next pages" data-section-kind="pager">
      {section.prev ? (
        <a className="pager__link pager__link--prev" href={href(section.prev.route)} data-pager="prev">
          <span className="pager__label">Previous</span>
          <span className="pager__title">{section.prev.label}</span>
        </a>
      ) : null}
      {section.next ? (
        <a className="pager__link pager__link--next" href={href(section.next.route)} data-pager="next">
          <span className="pager__label">Next</span>
          <span className="pager__title">{section.next.label}</span>
        </a>
      ) : null}
    </nav>
  );
}
