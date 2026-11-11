import { useState } from "react";

export default function TaskList({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({title: item.title ?? "", description: item.description ?? '', completed: item.completed ?? false});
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

            <label className="field"><span>Title</span><input type="text" value={edit.title ?? ""} onChange={(event) => setEdit({...edit, title: event.target.value})} /></label>

            <label className="field"><span>Description</span><input type="text" value={edit.description ?? ""} onChange={(event) => setEdit({...edit, description: event.target.value})} /></label>

            <label className="field field--inline"><span>Completed</span><input type="checkbox" checked={Boolean(edit.completed)} onChange={(event) => setEdit({...edit, completed: event.target.checked})} /></label>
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
              checked={Boolean(item.completed)}
              disabled={busy}
              onChange={() => run(() => onToggle(item))}
              aria-label={`Toggle completed for ${item.title}`}
            />
          </label>
          <div className="item__text">
            <p className="item__title">{item.title}</p>
          <p className="item__description">Description: {item.description}</p>
          <p className="item__description">Completed: {item.completed}</p>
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
