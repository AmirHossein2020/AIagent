import ServiceForm from "../components/ServiceForm.jsx";
import ServiceList from "../components/ServiceList.jsx";

export default function ServicePage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Service</h2>
      <ServiceForm onCreate={onCreate} />
      <ServiceList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
