import { SITE } from "../site.js";
import SiteNav from "./SiteNav.jsx";
import { href } from "../router.js";

export default function SiteHeader({ route }) {
  return (
    <header className="site-header">
      <div className="site-header__inner">
        <a className="site-title" href={href(SITE.homeRoute)}>
          {SITE.title}
        </a>
        <SiteNav items={SITE.primaryNav} label="Primary" route={route} />
      </div>
    </header>
  );
}
