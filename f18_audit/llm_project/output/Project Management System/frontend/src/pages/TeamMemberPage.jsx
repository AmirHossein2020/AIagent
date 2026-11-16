import TeamMemberForm from "../components/TeamMemberForm.jsx";
import TeamMemberList from "../components/TeamMemberList.jsx";

export default function TeamMemberPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>TeamMember</h2>
      <TeamMemberForm onCreate={onCreate} />
      <TeamMemberList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
