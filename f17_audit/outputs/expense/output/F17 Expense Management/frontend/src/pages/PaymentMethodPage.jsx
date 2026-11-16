import PaymentMethodForm from "../components/PaymentMethodForm.jsx";
import PaymentMethodList from "../components/PaymentMethodList.jsx";

export default function PaymentMethodPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>PaymentMethod</h2>
      <PaymentMethodForm onCreate={onCreate} />
      <PaymentMethodList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
