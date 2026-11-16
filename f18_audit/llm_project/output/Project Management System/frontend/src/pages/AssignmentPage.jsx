import AssignmentForm from "../components/AssignmentForm.jsx";
import AssignmentList from "../components/AssignmentList.jsx";

export default function AssignmentPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Assignment</h2>
      <AssignmentForm onCreate={onCreate} />
      <AssignmentList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
