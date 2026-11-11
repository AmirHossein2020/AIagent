import StaffMemberForm from "../components/StaffMemberForm.jsx";
import StaffMemberList from "../components/StaffMemberList.jsx";

export default function StaffMemberPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>StaffMember</h2>
      <StaffMemberForm onCreate={onCreate} />
      <StaffMemberList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
