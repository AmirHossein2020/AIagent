import CartItemForm from "../components/CartItemForm.jsx";
import CartItemList from "../components/CartItemList.jsx";

export default function CartItemPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>CartItem</h2>
      <CartItemForm onCreate={onCreate} />
      <CartItemList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
