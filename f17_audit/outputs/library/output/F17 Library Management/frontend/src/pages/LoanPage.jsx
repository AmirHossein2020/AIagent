import LoanForm from "../components/LoanForm.jsx";
import LoanList from "../components/LoanList.jsx";

export default function LoanPage({ items, onCreate, onUpdate, onDelete, onToggle }) {
  return (
    <section className="page">
      <h2>Loan</h2>
      <LoanForm onCreate={onCreate} />
      <LoanList items={items} onUpdate={onUpdate} onDelete={onDelete} />
    </section>
  );
}
