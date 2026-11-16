import EnrolmentForm from "../components/EnrolmentForm.jsx";
import EnrolmentList from "../components/EnrolmentList.jsx";

export default function EnrolmentPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Enrolment</h2>
      <EnrolmentForm onCreate={onCreate} />
      <EnrolmentList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
