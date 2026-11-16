import { SITE } from "../site.js";
import { href } from "../router.js";

// An unknown route is answered by the application, not by a redirect to the source
// site: no inspected page matches, and the app says so.
export default function NotFoundPage({ route }) {
  return (
    <article className="page not-found" data-page-id="not-found" data-route="not-found">
      <header className="page-header">
        <p className="page-route">
          <code>{route}</code>
        </p>
        <h1 className="page-title">Page not found</h1>
      </header>
      <p>No inspected page of this website declares that route.</p>
      <p>
        Inspected routes: <code>{SITE.pages.map((page) => page.route).join(", ")}</code>
      </p>
      <p>
        <a className="button" href={href(SITE.homeRoute)}>
          Go to {SITE.homeRoute}
        </a>
      </p>
    </article>
  );
}
