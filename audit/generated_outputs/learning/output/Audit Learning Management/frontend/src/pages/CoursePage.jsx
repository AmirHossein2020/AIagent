import CourseForm from "../components/CourseForm.jsx";
import CourseList from "../components/CourseList.jsx";

export default function CoursePage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Course</h2>
      <CourseForm onCreate={onCreate} />
      <CourseList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
