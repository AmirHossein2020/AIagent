import { useState } from "react";

export default function SupplierList({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({name: item.name ?? "", contact_info: item.contact_info ?? ''});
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

            <label className="field"><span>Contact info</span><input type="text" value={edit.contact_info ?? ""} onChange={(event) => setEdit({...edit, contact_info: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.name}</p>
          <p className="item__description">Name: {item.name}</p>
          <p className="item__description">Contact info: {item.contact_info}</p>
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
