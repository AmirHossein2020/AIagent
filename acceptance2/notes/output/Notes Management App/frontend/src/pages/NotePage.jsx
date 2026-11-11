import NoteForm from "../components/NoteForm.jsx";
import NoteList from "../components/NoteList.jsx";

export default function NotePage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Note</h2>
      <NoteForm onCreate={onCreate} />
      <NoteList items={items} onUpdate={onUpdate} onDelete={onDelete} onToggle={onToggle} />
    </section>
  );
}
