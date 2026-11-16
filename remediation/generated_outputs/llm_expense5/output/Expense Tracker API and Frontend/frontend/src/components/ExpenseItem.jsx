import { useState } from "react";

export default function ExpenseItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({description: item.description ?? "", amount: item.amount ?? 0, spent_date: item.spent_date ?? "", recorded_at: item.recorded_at ?? "", category: item.category ?? "", payment_method: item.payment_method ?? ""});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (actionError) {
      setError(actionError.message || "The action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSave(event) {
    event.preventDefault();
    await run(async () => {
      await onUpdate(item, edit);
      setEditing(false);
    });
  }

  return (
    <li className="item">
      {editing ? (
        <form className="item__edit" onSubmit={handleSave}>

            <label className="field"><span>Description</span><input type="text" value={edit.description ?? ""} onChange={(event) => setEdit({...edit, description: event.target.value})} /></label>

            <label className="field"><span>Amount</span><input type="number" value={edit.amount ?? ""} onChange={(event) => setEdit({...edit, amount: event.target.value})} /></label>

            <label className="field"><span>Spent date</span><input type="date" value={edit.spent_date ?? ""} onChange={(event) => setEdit({...edit, spent_date: event.target.value})} /></label>

            <label className="field"><span>Recorded at</span><input type="text" value={edit.recorded_at ?? ""} onChange={(event) => setEdit({...edit, recorded_at: event.target.value})} /></label>

            <label className="field"><span>Category</span><input type="number" value={edit.category ?? ""} onChange={(event) => setEdit({...edit, category: event.target.value})} /></label>

            <label className="field"><span>Payment method</span><input type="number" value={edit.payment_method ?? ""} onChange={(event) => setEdit({...edit, payment_method: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.category}</p>
          <p className="item__description">Description: {item.description}</p>
          <p className="item__description">Amount: {item.amount}</p>
          <p className="item__description">Spent date: {item.spent_date}</p>
          <p className="item__description">Recorded at: {item.recorded_at}</p>
          <p className="item__description">Category: {item.category}</p>
          <p className="item__description">Payment method: {item.payment_method}</p>
          </div>
          <div className="item__actions">
            <button type="button" className="button" onClick={() => setEditing(true)} disabled={busy}>Edit</button>
            <button type="button" className="button button--danger" onClick={() => run(() => onDelete(item))} disabled={busy}>
              Delete
            </button>
          </div>
        </div>
      )}
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </li>
  );
}
