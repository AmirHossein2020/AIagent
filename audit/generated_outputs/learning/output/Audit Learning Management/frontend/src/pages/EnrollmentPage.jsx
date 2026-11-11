import EnrollmentForm from "../components/EnrollmentForm.jsx";
import EnrollmentList from "../components/EnrollmentList.jsx";

export default function EnrollmentPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Enrollment</h2>
      <EnrollmentForm onCreate={onCreate} />
      <EnrollmentList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
