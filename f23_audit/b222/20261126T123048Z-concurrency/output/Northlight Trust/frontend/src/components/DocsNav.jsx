import { href } from "../router.js";
import { SITE } from "../site.js";

// The documentation sidebar is generated from the brief's docs pages, so a page and
// its navigation come from the same record and cannot disagree.
export default function DocsNav({ current }) {
  const groups = SITE.docsNav || [];
  if (!groups.length) {
    return null;
  }
  return (
    <aside className="docs-nav" aria-label="Documentation">
      <a className="docs-nav__home" href={href(SITE.home.route)}>{SITE.brand.monogram} docs</a>
      {groups.map((group) => (
        <section className="docs-nav__group" key={group.label}>
          <h2 className="docs-nav__label">{group.label}</h2>
          <ul className="docs-nav__list">
            {group.items.map((item) => (
              <li key={item.route}>
                <a
                  className={"docs-nav__link" + (item.page_id === current ? " docs-nav__link--active" : "")}
                  href={href(item.route)}
                  data-docs-link={item.page_id}
                  aria-current={item.page_id === current ? "page" : undefined}
                >
                  {item.label}
                </a>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </aside>
  );
}
