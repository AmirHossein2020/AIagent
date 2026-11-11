import { useState } from "react";

export default function SpendEntryList({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({amount: item.amount ?? 0, occurred_at: item.occurred_at ?? "", spend_type: item.spend_type ?? "", payment_method: item.payment_method ?? ""});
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

            <label className="field"><span>Amount</span><input type="number" value={edit.amount ?? ""} onChange={(event) => setEdit({...edit, amount: event.target.value})} /></label>

            <label className="field"><span>Occurred at</span><input type="text" value={edit.occurred_at ?? ""} onChange={(event) => setEdit({...edit, occurred_at: event.target.value})} /></label>

            <label className="field"><span>Spend type</span><input type="number" value={edit.spend_type ?? ""} onChange={(event) => setEdit({...edit, spend_type: event.target.value})} /></label>

            <label className="field"><span>Payment method</span><input type="number" value={edit.payment_method ?? ""} onChange={(event) => setEdit({...edit, payment_method: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.spend_type}</p>
          <p className="item__description">Amount: {item.amount}</p>
          <p className="item__description">Occurred at: {item.occurred_at}</p>
          <p className="item__description">Spend type: {item.spend_type}</p>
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
