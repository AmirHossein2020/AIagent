import { useState } from "react";

export default function OrderItemItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({order: item.order ?? "", menu_item: item.menu_item ?? "", quantity: item.quantity ?? 0, unit_price: item.unit_price ?? 0});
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

            <label className="field"><span>Order</span><input type="number" value={edit.order ?? ""} onChange={(event) => setEdit({...edit, order: event.target.value})} /></label>

            <label className="field"><span>Menu item</span><input type="number" value={edit.menu_item ?? ""} onChange={(event) => setEdit({...edit, menu_item: event.target.value})} /></label>

            <label className="field"><span>Quantity</span><input type="number" value={edit.quantity ?? ""} onChange={(event) => setEdit({...edit, quantity: event.target.value})} /></label>

            <label className="field"><span>Unit price</span><input type="number" value={edit.unit_price ?? ""} onChange={(event) => setEdit({...edit, unit_price: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.order}</p>
          <p className="item__description">Order: {item.order}</p>
          <p className="item__description">Menu item: {item.menu_item}</p>
          <p className="item__description">Quantity: {item.quantity}</p>
          <p className="item__description">Unit price: {item.unit_price}</p>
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
