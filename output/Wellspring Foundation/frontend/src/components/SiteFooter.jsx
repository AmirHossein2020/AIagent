import { SITE } from "../site.js";
import { href } from "../router.js";

export default function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="site-footer__inner">
        <div className="site-footer__brand">
          <span className="brand__mark brand__mark--footer" aria-hidden="true">{SITE.brand.monogram}</span>
          <p className="site-footer__name">{SITE.brand.name}</p>
          <p className="site-footer__blurb">{SITE.brand.description}</p>
        </div>
        <nav className="site-footer__nav" aria-label="Footer">
          <ul className="site-footer__list">
            {SITE.nav.map((item) => (
              <li key={"footer-" + item.route}>
                <a className="footer-link" href={href(item.route)}>{item.label}</a>
              </li>
            ))}
          </ul>
        </nav>
        <div className="site-footer__notes">
          <p data-inspired-by={SITE.inspiredBy.url}>
            {SITE.inspiredBy.statement}
          </p>
          <p className="site-footer__fine">{SITE.disclaimers.sample}</p>
          <p className="site-footer__fine">© {new Date().getFullYear()} {SITE.brand.name}. Built as a demonstration.</p>
        </div>
      </div>
    </footer>
  );
}
