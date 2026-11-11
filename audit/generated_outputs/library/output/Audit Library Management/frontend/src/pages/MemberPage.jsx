import MemberForm from "../components/MemberForm.jsx";
import MemberList from "../components/MemberList.jsx";

export default function MemberPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Member</h2>
      <MemberForm onCreate={onCreate} />
      <MemberList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
