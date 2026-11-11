import CustomerForm from "../components/CustomerForm.jsx";
import CustomerList from "../components/CustomerList.jsx";

export default function CustomerPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Customer</h2>
      <CustomerForm onCreate={onCreate} />
      <CustomerList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
