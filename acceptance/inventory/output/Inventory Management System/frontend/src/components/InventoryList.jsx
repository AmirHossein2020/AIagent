import InventoryItem from "./InventoryItem.jsx";

export default function InventoryList({ items, onToggle, onUpdate, onDelete }) {
  if (!items.length) {
    return <p className="empty-state">No items yet. Add the first one above.</p>;
  }
  return (
    <ul className="item-list">
      {items.map((item) => (
        <InventoryItem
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
