import AppointmentForm from "../components/AppointmentForm.jsx";
import AppointmentList from "../components/AppointmentList.jsx";

export default function AppointmentPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Appointment</h2>
      <AppointmentForm onCreate={onCreate} />
      <AppointmentList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
