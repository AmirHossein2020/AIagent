import SectionBlock from "./SectionBlock.jsx";
import ObservedAsset from "./ObservedAsset.jsx";
import ObservedForm from "./ObservedForm.jsx";

export default function PageLayout({ page, route }) {
  if (!page) {
    return null;
  }
  return (
    <article className="page" data-page-id={page.id} data-route={page.route}>
      <header className="page-header">
        <p className="page-route">
          <code>{page.route}</code> · page id <code>{page.id}</code>
        </p>
        <h1 className="page-title">{page.title || page.route}</h1>
        {page.purpose ? (
          <p className="page-purpose">
            purpose: {page.purpose} ({page.purposeBasis || "unknown"})
          </p>
        ) : null}
      </header>

      {page.sections.length === 0 ? (
        <p className="page-empty">This page declared no sections.</p>
      ) : (
        page.sections.map((section, index) => (
          <SectionBlock key={page.id + "-section-" + index} section={section} order={index} />
        ))
      )}

      {page.images.length > 0 ? (
        <section className="section section--assets" aria-label="Observed images">
          <h2 className="section-title">Images observed on this page</h2>
          <div className="asset-grid">
            {page.images.map((image) => (
              <ObservedAsset key={image.url} image={image} />
            ))}
          </div>
        </section>
      ) : null}

      {page.forms.length > 0 ? (
        <section className="section section--forms" aria-label="Observed forms">
          <h2 className="section-title">Forms observed on this page</h2>
          {page.forms.map((form, index) => (
            <ObservedForm key={page.id + "-form-" + index} form={form} />
          ))}
        </section>
      ) : null}
    </article>
  );
}
