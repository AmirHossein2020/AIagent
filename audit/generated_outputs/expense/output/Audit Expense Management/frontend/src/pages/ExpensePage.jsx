import ExpenseForm from "../components/ExpenseForm.jsx";
import ExpenseList from "../components/ExpenseList.jsx";

export default function ExpensePage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Expense</h2>
      <ExpenseForm onCreate={onCreate} />
      <ExpenseList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
