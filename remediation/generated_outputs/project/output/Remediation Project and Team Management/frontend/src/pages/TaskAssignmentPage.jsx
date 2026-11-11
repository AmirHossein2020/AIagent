import TaskAssignmentForm from "../components/TaskAssignmentForm.jsx";
import TaskAssignmentList from "../components/TaskAssignmentList.jsx";

export default function TaskAssignmentPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>TaskAssignment</h2>
      <TaskAssignmentForm onCreate={onCreate} />
      <TaskAssignmentList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
