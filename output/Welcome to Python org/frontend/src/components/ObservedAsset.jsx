// An image observed on the source page, rendered as an alt-text placeholder.
// The source URL is recorded, never requested: the generated application has no
// runtime dependency on the site it was reconstructed from.
export default function ObservedAsset({ image }) {
  return (
    <figure className="asset" data-asset-src={image.url}>
      <div className="asset__placeholder" role="img" aria-label={image.alt || "observed image"}>
        {image.alt || "image"}
      </div>
      <figcaption className="asset__caption">
        {image.alt ? image.alt + " · " : ""}
        <span className="source-url">{image.url}</span>
      </figcaption>
    </figure>
  );
}
