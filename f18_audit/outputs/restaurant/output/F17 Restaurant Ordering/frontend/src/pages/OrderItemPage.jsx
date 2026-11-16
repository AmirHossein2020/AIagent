import OrderItemForm from "../components/OrderItemForm.jsx";
import OrderItemList from "../components/OrderItemList.jsx";

export default function OrderItemPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>OrderItem</h2>
      <OrderItemForm onCreate={onCreate} />
      <OrderItemList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
