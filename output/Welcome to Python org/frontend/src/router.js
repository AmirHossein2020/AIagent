// Hash routing: the application is a static bundle, so a declared route such as
// "/guides/" is addressed as "#/guides/". No server rewrite is required and the
// route survives a reload or a copied link.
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
