import Section from "./Section.jsx";
import DocsNav from "./DocsNav.jsx";

export default function PageLayout({ page }) {
  if (!page) {
    return null;
  }
  const first = page.sections[0];
  const firstIsLead = first && (first.kind === "hero" || first.kind === "article" || first.kind === "product");
  const body = (
    <>
      {firstIsLead ? null : (
        <header className="page-header">
          <p className="page-header__eyebrow">{page.navLabel}</p>
          <h1 className="page-header__title">{page.title}</h1>
          <p className="page-header__summary">{page.summary}</p>
        </header>
      )}
      <div className="page__sections">
        {page.sections.map((section, index) => (
          <Section key={page.id + "-section-" + index} section={section} index={index} />
        ))}
      </div>
    </>
  );
  if (page.layout === "docs") {
    return (
      <article className="page page--docs" data-page-id={page.id} data-route={page.route}>
        <DocsNav current={page.id} />
        <div className="page__body">{body}</div>
      </article>
    );
  }
  return (
    <article className="page" data-page-id={page.id} data-route={page.route}>
      {body}
    </article>
  );
}
