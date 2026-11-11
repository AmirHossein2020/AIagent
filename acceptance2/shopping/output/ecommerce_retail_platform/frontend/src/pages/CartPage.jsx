import CartForm from "../components/CartForm.jsx";
import CartList from "../components/CartList.jsx";

export default function CartPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Cart</h2>
      <CartForm onCreate={onCreate} />
      <CartList items={items} onUpdate={onUpdate} onDelete={onDelete} onToggle={onToggle} />
    </section>
  );
}
