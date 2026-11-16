import StudentForm from "../components/StudentForm.jsx";
import StudentList from "../components/StudentList.jsx";

export default function StudentPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Student</h2>
      <StudentForm onCreate={onCreate} />
      <StudentList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
