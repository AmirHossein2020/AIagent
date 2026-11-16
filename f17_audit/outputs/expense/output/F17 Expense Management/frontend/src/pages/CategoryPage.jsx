import CategoryForm from "../components/CategoryForm.jsx";
import CategoryList from "../components/CategoryList.jsx";

export default function CategoryPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Category</h2>
      <CategoryForm onCreate={onCreate} />
      <CategoryList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
