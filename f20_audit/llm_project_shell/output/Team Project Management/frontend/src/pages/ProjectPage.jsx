import ProjectForm from "../components/ProjectForm.jsx";
import ProjectList from "../components/ProjectList.jsx";

export default function ProjectPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Project</h2>
      <ProjectForm onCreate={onCreate} />
      <ProjectList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
