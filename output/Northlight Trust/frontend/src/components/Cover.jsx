import { hueOf, initialOf } from "../search.js";

// Cover art is generated, not fetched: a deterministic hue per title plus its
// initials. The site ships with no photography and requests nothing from the
// reference, so the grid still looks composed.
export default function Cover({ label, seed }) {
  const hue = hueOf(seed || label);
  return (
    <div className="cover" style={{ "--cover-hue": hue }} aria-hidden="true">
      <span className="cover__rules" />
      <span className="cover__initials">{initialOf(label)}</span>
    </div>
  );
}
