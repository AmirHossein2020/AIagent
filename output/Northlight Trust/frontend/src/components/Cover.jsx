import { hueOf } from "../search.js";

// Original cover art, generated rather than fetched: a deterministic palette per
// product and an abstract motif for its kind. No photography, no remote request.
export default function Cover({ label, seed, motif = "book", large = false }) {
  const hue = hueOf(seed || label);
  return (
    <div
      className={"cover cover--" + motif + (large ? " cover--large" : "")}
      style={{ "--cover-hue": hue }}
      role="img"
      aria-label={label + " — illustrated product art"}
    >
      <span className="cover__wash" />
      <span className="cover__shape cover__shape--a" />
      <span className="cover__shape cover__shape--b" />
      <span className="cover__shape cover__shape--c" />
      <span className="cover__stitch" />
      <span className="cover__label">{label}</span>
    </div>
  );
}
