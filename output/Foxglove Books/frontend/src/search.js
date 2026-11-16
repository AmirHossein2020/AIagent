// Text matching shared by the searchable surfaces. Accents and case are folded so
// "cafe" finds "Café", and every word of the query has to appear somewhere in the
// record, which makes multi-word search behave the way people expect.
export function normalise(text) {
  return String(text || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

export function matches(haystack, query) {
  const wanted = normalise(query).trim();
  if (!wanted) {
    return true;
  }
  const text = normalise(haystack);
  return wanted.split(/\s+/).every((term) => text.includes(term));
}

export function initialOf(text, count = 2) {
  return String(text || "")
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, count)
    .map((word) => word[0].toUpperCase())
    .join("");
}

export function hueOf(text) {
  let hash = 0;
  for (const character of String(text || "")) {
    hash = (hash * 31 + character.charCodeAt(0)) % 360;
  }
  return hash;
}
