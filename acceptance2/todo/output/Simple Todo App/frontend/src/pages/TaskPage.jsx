import TaskForm from "../components/TaskForm.jsx";
import TaskList from "../components/TaskList.jsx";

export default function TaskPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Task</h2>
      <TaskForm onCreate={onCreate} />
      <TaskList items={items} onUpdate={onUpdate} onDelete={onDelete} onToggle={onToggle} />
    </section>
  );
}
