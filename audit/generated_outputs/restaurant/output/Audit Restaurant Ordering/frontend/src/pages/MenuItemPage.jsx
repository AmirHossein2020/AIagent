import MenuItemForm from "../components/MenuItemForm.jsx";
import MenuItemList from "../components/MenuItemList.jsx";

export default function MenuItemPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>MenuItem</h2>
      <MenuItemForm onCreate={onCreate} />
      <MenuItemList items={items} onUpdate={onUpdate} onDelete={onDelete} onToggle={onToggle} />
    </section>
  );
}
