import { useEffect, useState } from "react";
import "./App.css";
import { SITE, pageForRoute } from "./site.js";
import { currentRoute } from "./router.js";
import SiteHeader from "./components/SiteHeader.jsx";
import SiteFooter from "./components/SiteFooter.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";
import PageEnUs from "./pages/PageEnUs.jsx";
import PageEnUsPrivacyWebsitesCookieSettings from "./pages/PageEnUsPrivacyWebsitesCookieSettings.jsx";
import PageEnUsProducts from "./pages/PageEnUsProducts.jsx";
import PageRoot from "./pages/PageRoot.jsx";

// Every declared page of the website plan, by its stable plan id. The shell is
// generated, so this table and route table can never disagree with the plan.
const PAGE_COMPONENTS = {
  "page-en-us": PageEnUs,
  "page-en-us-privacy-websites-cookie-settings": PageEnUsPrivacyWebsitesCookieSettings,
  "page-en-us-products": PageEnUsProducts,
  "page-root": PageRoot,
};

export default function App() {
  const [route, setRoute] = useState(currentRoute());

  const page = pageForRoute(route);
  const PageComponent = page ? PAGE_COMPONENTS[page.id] : NotFoundPage;

  useEffect(() => {
    function handleRouteChange() {
      setRoute(currentRoute());
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", handleRouteChange);
    return () => window.removeEventListener("hashchange", handleRouteChange);
  }, []);

  // A multi-page site has a per-page document title; the shell sets it from the
  // plan's observed title for the route that is being rendered.
  useEffect(() => {
    const current = pageForRoute(route);
    if (!current) {
      document.title = "Page not found | " + SITE.title;
    } else if (current.title && current.title !== SITE.title) {
      document.title = current.title + " | " + SITE.title;
    } else {
      document.title = SITE.title;
    }
  }, [route]);

  return (
    <div className="site" data-plan-id={SITE.planId}>
      <a
        className="skip-link"
        href="#main"
        onClick={(event) => {
          // The hash is the application's route, so the skip link moves focus
          // instead of changing the route to "main".
          event.preventDefault();
          const main = document.getElementById("main");
          if (main) {
            main.focus();
            main.scrollIntoView();
          }
        }}
      >
        Skip to content
      </a>
      <SiteHeader route={route} />
      <main className="app-main" id="main" tabIndex={-1} data-page-id={page ? page.id : "not-found"}>
        {PageComponent ? (
          <PageComponent route={route} />
        ) : (
          <NotFoundPage route={route} />
        )}
      </main>
      <SiteFooter />
    </div>
  );
}
