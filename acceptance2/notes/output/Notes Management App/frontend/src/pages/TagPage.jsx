import TagForm from "../components/TagForm.jsx";
import TagList from "../components/TagList.jsx";

export default function TagPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Tag</h2>
      <TagForm onCreate={onCreate} />
      <TagList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
