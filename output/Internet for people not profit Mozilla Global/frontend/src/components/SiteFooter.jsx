import { SITE } from "../site.js";
import SiteNav from "./SiteNav.jsx";

export default function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="site-footer__inner">
        <SiteNav items={SITE.footerNav} label="Footer" route="" />
        <p className="site-footer__note">
          Reconstructed from <span className="source-url">{SITE.sourceUrl}</span> by
          deterministic generation from a website specification. Destinations that
          were not inspected are marked and are not links.
        </p>
      </div>
    </footer>
  );
}
