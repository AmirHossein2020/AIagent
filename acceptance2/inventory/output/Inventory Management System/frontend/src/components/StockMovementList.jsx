import { useState } from "react";

export default function StockMovementList({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({product: item.product ?? 0, supplier: item.supplier ?? 0, quantity: item.quantity ?? 0, movement_type: item.movement_type ?? 'in', timestamp: item.timestamp ?? ""});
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

            <label className="field"><span>Product</span><input type="number" value={edit.product ?? ""} onChange={(event) => setEdit({...edit, product: event.target.value})} /></label>

            <label className="field"><span>Supplier</span><input type="number" value={edit.supplier ?? ""} onChange={(event) => setEdit({...edit, supplier: event.target.value})} /></label>

            <label className="field"><span>Quantity</span><input type="number" value={edit.quantity ?? ""} onChange={(event) => setEdit({...edit, quantity: event.target.value})} /></label>

            <label className="field"><span>Movement type</span><input type="text" value={edit.movement_type ?? ""} onChange={(event) => setEdit({...edit, movement_type: event.target.value})} /></label>

            <label className="field"><span>Timestamp</span><input type="text" value={edit.timestamp ?? ""} onChange={(event) => setEdit({...edit, timestamp: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.movement_type}</p>
          <p className="item__description">Product: {item.product}</p>
          <p className="item__description">Supplier: {item.supplier}</p>
          <p className="item__description">Quantity: {item.quantity}</p>
          <p className="item__description">Movement type: {item.movement_type}</p>
          <p className="item__description">Timestamp: {item.timestamp}</p>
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
