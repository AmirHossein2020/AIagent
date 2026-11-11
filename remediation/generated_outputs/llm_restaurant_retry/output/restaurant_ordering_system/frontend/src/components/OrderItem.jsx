import { useState } from "react";

export default function OrderItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({customer: item.customer ?? "", status: item.status ?? 'pending', order_date: item.order_date ?? ""});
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

            <label className="field"><span>Customer</span><input type="number" value={edit.customer ?? ""} onChange={(event) => setEdit({...edit, customer: event.target.value})} /></label>

            <label className="field"><span>Status</span><input type="text" value={edit.status ?? ""} onChange={(event) => setEdit({...edit, status: event.target.value})} /></label>

            <label className="field"><span>Order date</span><input type="text" value={edit.order_date ?? ""} onChange={(event) => setEdit({...edit, order_date: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.customer}</p>
          <p className="item__description">Customer: {item.customer}</p>
          <p className="item__description">Status: {item.status}</p>
          <p className="item__description">Order date: {item.order_date}</p>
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
