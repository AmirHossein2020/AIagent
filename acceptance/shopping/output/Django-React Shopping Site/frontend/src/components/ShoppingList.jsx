import ShoppingItem from "./ShoppingItem.jsx";

export default function ShoppingList({ items, onToggle, onUpdate, onDelete }) {
  if (!items.length) {
    return <p className="empty-state">No items yet. Add the first one above.</p>;
  }
  return (
    <ul className="item-list">
      {items.map((item) => (
        <ShoppingItem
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
