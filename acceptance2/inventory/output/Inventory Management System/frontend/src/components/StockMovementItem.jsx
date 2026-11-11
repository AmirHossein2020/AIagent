import StockMovementList from "./StockMovementList.jsx";

export default function StockMovementItem({ items, onToggle, onUpdate, onDelete }) {
  if (!items.length) {
    return <p className="empty-state">No records yet. Add the first one above.</p>;
  }
  return (
    <ul className="item-list">
      {items.map((item) => (
        <StockMovementList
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
