import OrderForm from "../components/OrderForm.jsx";
import OrderList from "../components/OrderList.jsx";

export default function OrderPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Order</h2>
      <OrderForm onCreate={onCreate} />
      <OrderList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
