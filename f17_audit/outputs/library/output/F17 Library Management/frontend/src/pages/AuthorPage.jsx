import AuthorForm from "../components/AuthorForm.jsx";
import AuthorList from "../components/AuthorList.jsx";

export default function AuthorPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Author</h2>
      <AuthorForm onCreate={onCreate} />
      <AuthorList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
