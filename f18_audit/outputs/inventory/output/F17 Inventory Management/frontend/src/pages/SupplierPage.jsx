import SupplierForm from "../components/SupplierForm.jsx";
import SupplierList from "../components/SupplierList.jsx";

export default function SupplierPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Supplier</h2>
      <SupplierForm onCreate={onCreate} />
      <SupplierList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
