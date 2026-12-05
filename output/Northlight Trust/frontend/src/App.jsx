import { useEffect, useState } from "react";
import "./App.css";
import { SITE, pageForRoute } from "./site.js";
import { currentRoute } from "./router.js";
import SiteHeader from "./components/SiteHeader.jsx";
import SiteFooter from "./components/SiteFooter.jsx";
import { BagProvider } from "./components/BagContext.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";
import PageHome from "./pages/PageHome.jsx";
import PageProgrammes from "./pages/PageProgrammes.jsx";
import PageAbout from "./pages/PageAbout.jsx";
import PageContact from "./pages/PageContact.jsx";

// One component per page of the brief. Generated, so this table and the route table
// in site.js cannot drift apart.
const PAGES = {
  "home": PageHome,
  "programmes": PageProgrammes,
  "about": PageAbout,
  "contact": PageContact,
};

export default function App() {
  const [route, setRoute] = useState(currentRoute());
  const page = pageForRoute(route);
  const PageComponent = page ? PAGES[page.id] : null;

  useEffect(() => {
    function onRouteChange() {
      setRoute(currentRoute());
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", onRouteChange);
    return () => window.removeEventListener("hashchange", onRouteChange);
  }, []);

  useEffect(() => {
    const current = pageForRoute(route);
    document.title = current ? current.title : "Page not found | " + SITE.brand.name;
  }, [route]);

  return (
    <BagProvider>
    <div className="site" data-brief-id={SITE.briefId} data-category={SITE.category}>
      <a className="skip-link" href="#content" onClick={(event) => {
        event.preventDefault();
        const main = document.getElementById("content");
        if (main) {
          main.focus();
          main.scrollIntoView();
        }
      }}>
        Skip to content
      </a>
      <SiteHeader route={route} />
      <main className="app-main" id="content" tabIndex={-1} data-page-id={page ? page.id : "not-found"}>
        {PageComponent ? <PageComponent /> : <NotFoundPage route={route} />}
      </main>
      <SiteFooter />
    </div>
    </BagProvider>
  );
}
