import StockMovementForm from "../components/StockMovementForm.jsx";
import StockMovementList from "../components/StockMovementList.jsx";

export default function StockMovementPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>StockMovement</h2>
      <StockMovementForm onCreate={onCreate} />
      <StockMovementList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
