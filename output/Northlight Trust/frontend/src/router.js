// Hash routing: the site is a static bundle, so "/catalogue/" is addressed as
// "#/catalogue/". No server rewrite is needed and a copied link keeps its page.
export function currentRoute() {
  const raw = window.location.hash.replace(/^#/, "");
  if (!raw) {
    return "/";
  }
  return raw.startsWith("/") ? raw : "/" + raw;
}

export function href(route) {
  return "#" + route;
}

export function navigate(route) {
  window.location.hash = route;
}
