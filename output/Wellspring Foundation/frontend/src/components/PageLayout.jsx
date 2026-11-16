import Section from "./Section.jsx";

export default function PageLayout({ page }) {
  if (!page) {
    return null;
  }
  const first = page.sections[0];
  const firstIsHero = first && first.kind === "hero";
  return (
    <article className="page" data-page-id={page.id} data-route={page.route}>
      {firstIsHero ? null : (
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
    </article>
  );
}
