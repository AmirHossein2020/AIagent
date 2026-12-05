import { useEffect, useState } from "react";
import { SITE } from "../site.js";
import { href } from "../router.js";
import { useBag } from "./BagContext.jsx";

export default function SiteHeader({ route }) {
  const [open, setOpen] = useState(false);
  const current = SITE.pages.find((page) => page.route === route);
  const { count } = useBag();

  // A navigation click is also a route change; the menu has to close or the new
  // page arrives behind an open panel on a phone.
  useEffect(() => {
    setOpen(false);
  }, [route]);

  return (
    <header className="site-header">
      <div className="site-header__inner">
        <a className="brand" href={href(SITE.home.route)} aria-label={SITE.brand.name + " home"}>
          <span className="brand__mark" aria-hidden="true">{SITE.brand.monogram}</span>
          <span className="brand__text">
            <span className="brand__name">{SITE.brand.name}</span>
            <span className="brand__tagline">{SITE.brand.tagline}</span>
          </span>
        </a>
        <button
          type="button"
          className="menu-toggle"
          aria-expanded={open}
          aria-controls="site-menu"
          data-menu-toggle="true"
          onClick={() => setOpen((value) => !value)}
        >
          <span className="menu-toggle__bars" aria-hidden="true" />
          {open ? "Close" : "Menu"}
        </button>
        <nav className="site-nav" aria-label="Primary">
          <ul className={"site-nav__list" + (open ? " site-nav__list--open" : "")} id="site-menu">
            {SITE.nav.map((item) => {
              const active = item.route === route;
              return (
                <li key={item.route} className="site-nav__item">
                  <a
                    className={active ? "nav-link nav-link--current" : "nav-link"}
                    href={href(item.route)}
                    data-route={item.route}
                    aria-current={active ? "page" : undefined}
                  >
                    {item.label}
                  </a>
                </li>
              );
            })}
          </ul>
        </nav>
        {SITE.commerce ? (
          <a className="header-bag" href={href("/catalogue/")} data-bag-link="true" aria-label={"Bag, " + count + (count === 1 ? " item" : " items")}>
            <span className="header-bag__label">Bag</span>
            <span className="header-bag__count" data-bag-header-count={count}>{count}</span>
          </a>
        ) : null}
      </div>
      {current ? <span className="site-header__progress" aria-hidden="true" /> : null}
    </header>
  );
}
