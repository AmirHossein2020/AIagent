import LoanList from "./LoanList.jsx";

export default function LoanItem({ items, onToggle, onUpdate, onDelete }) {
  if (!items.length) {
    return <p className="empty-state">No records yet. Add the first one above.</p>;
  }
  return (
    <ul className="item-list">
      {items.map((item) => (
        <LoanList
          key={item.id}
          item={item}
          onToggle={onToggle}
          onUpdate={onUpdate}
          onDelete={onDelete}
        />
      ))}
    </ul>
  );
}
