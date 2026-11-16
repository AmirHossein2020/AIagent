import BookForm from "../components/BookForm.jsx";
import BookList from "../components/BookList.jsx";

export default function BookPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Book</h2>
      <BookForm onCreate={onCreate} />
      <BookList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
