import LessonForm from "../components/LessonForm.jsx";
import LessonList from "../components/LessonList.jsx";

export default function LessonPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Lesson</h2>
      <LessonForm onCreate={onCreate} />
      <LessonList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
