import { useState } from "react";

export default function MenuItemList({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({name: item.name ?? "", price: item.price ?? 0, category: item.category ?? 0, available: item.available ?? true});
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

            <label className="field"><span>Name</span><input type="text" value={edit.name ?? ""} onChange={(event) => setEdit({...edit, name: event.target.value})} /></label>

            <label className="field"><span>Price</span><input type="number" value={edit.price ?? ""} onChange={(event) => setEdit({...edit, price: event.target.value})} /></label>

            <label className="field"><span>Category</span><input type="number" value={edit.category ?? ""} onChange={(event) => setEdit({...edit, category: event.target.value})} /></label>

            <label className="field field--inline"><span>Available</span><input type="checkbox" checked={Boolean(edit.available)} onChange={(event) => setEdit({...edit, available: event.target.checked})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <label className="item__check">
            <input
              type="checkbox"
              checked={Boolean(item.available)}
              disabled={busy}
              onChange={() => run(() => onToggle(item))}
              aria-label={`Toggle available for ${item.name}`}
            />
          </label>
          <div className="item__text">
            <p className="item__title">{item.name}</p>
          <p className="item__description">Name: {item.name}</p>
          <p className="item__description">Price: {item.price}</p>
          <p className="item__description">Category: {item.category}</p>
          <p className="item__description">Available: {item.available}</p>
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
