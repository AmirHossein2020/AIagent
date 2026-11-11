import SpendEntryForm from "../components/SpendEntryForm.jsx";
import SpendEntryList from "../components/SpendEntryList.jsx";

export default function SpendEntryPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>SpendEntry</h2>
      <SpendEntryForm onCreate={onCreate} />
      <SpendEntryList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
