import SpendTypeForm from "../components/SpendTypeForm.jsx";
import SpendTypeList from "../components/SpendTypeList.jsx";

export default function SpendTypePage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>SpendType</h2>
      <SpendTypeForm onCreate={onCreate} />
      <SpendTypeList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
