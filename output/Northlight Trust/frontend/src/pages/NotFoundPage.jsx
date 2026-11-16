import { SITE } from "../site.js";
import { href } from "../router.js";

export default function NotFoundPage({ route }) {
  return (
    <article className="page not-found" data-page-id="not-found" data-route="not-found">
      <header className="page-header">
        <p className="page-header__eyebrow">404</p>
        <h1 className="page-header__title">That page is not on this site</h1>
        <p className="page-header__summary">
          Nothing here answers <code>{route}</code>. Every page this site publishes is listed below.
        </p>
      </header>
      <ul className="not-found__routes">
        {SITE.pages.map((page) => (
          <li key={page.id}>
            <a className="button button--ghost button--small" href={href(page.route)}>{page.navLabel}</a>
          </li>
        ))}
      </ul>
      <p>
        <a className="button" href={href(SITE.home.route)}>Back to {SITE.brand.name}</a>
      </p>
    </article>
  );
}
