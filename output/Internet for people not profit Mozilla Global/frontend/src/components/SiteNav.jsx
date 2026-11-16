import { href } from "../router.js";

// A navigation item is one of three things, and the difference is the point:
// an internal destination that was inspected (a link to its declared route), an
// internal destination that was *not* inspected (not a link: no destination is
// invented), or an external destination (its observed URL, never fetched).
export default function SiteNav({ items, label, route }) {
  if (!items || items.length === 0) {
    return null;
  }
  return (
    <nav className="site-nav" aria-label={label}>
      <ul className="site-nav__list">
        {items.map((item) => {
          const current = item.kind === "internal" && item.route === route;
          if (item.kind === "unresolved") {
            return (
              <li key={item.key} className="site-nav__item">
                <span
                  className="nav-link nav-link--unresolved"
                  aria-disabled="true"
                  data-unresolved={item.target}
                  title={item.reason || "Not inspected"}
                >
                  {item.label}
                </span>
              </li>
            );
          }
          if (item.kind === "external") {
            return (
              <li key={item.key} className="site-nav__item">
                <a
                  className="nav-link nav-link--external"
                  href={item.target}
                  rel="noopener noreferrer"
                  target="_blank"
                  data-external={item.target}
                >
                  {item.label}
                </a>
              </li>
            );
          }
          return (
            <li key={item.key} className="site-nav__item">
              <a
                className={current ? "nav-link nav-link--current" : "nav-link"}
                href={href(item.route)}
                data-route={item.route}
                aria-current={current ? "page" : undefined}
              >
                {item.label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
