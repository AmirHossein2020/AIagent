// One section of a declared page: its order, its inferred role and its heading,
// plus the amount of body content the inspection measured. The copy itself was
// never captured (Phase 3 records structure, not text), so the block shows the
// measurement instead of inventing prose.
export default function SectionBlock({ section, order }) {
  return (
    <section
      className={"section section--" + (section.role || "content")}
      data-section-index={order}
      data-section-role={section.role || "content"}
      data-section-basis={section.roleBasis || "unknown"}
    >
      {section.heading ? (
        <h2 className="section-title">{section.heading}</h2>
      ) : (
        <h2 className="section-title section-title--role">{section.role || "content"} section</h2>
      )}
      <p className="section-measure">
        {section.textLength} character(s) of text · {section.linkCount} link(s) observed
        {section.componentId ? " · component " + section.componentId : ""}
      </p>
    </section>
  );
}
