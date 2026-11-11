import { useState } from "react";

export default function TaskItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({project: item.project ?? 0, title: item.title ?? "", priority: item.priority ?? 'low', due_date: item.due_date ?? "", status: item.status ?? 'todo'});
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

            <label className="field"><span>Project</span><input type="number" value={edit.project ?? ""} onChange={(event) => setEdit({...edit, project: event.target.value})} /></label>

            <label className="field"><span>Title</span><input type="text" value={edit.title ?? ""} onChange={(event) => setEdit({...edit, title: event.target.value})} /></label>

            <label className="field"><span>Priority</span><input type="text" value={edit.priority ?? ""} onChange={(event) => setEdit({...edit, priority: event.target.value})} /></label>

            <label className="field"><span>Due date</span><input type="date" value={edit.due_date ?? ""} onChange={(event) => setEdit({...edit, due_date: event.target.value})} /></label>

            <label className="field"><span>Status</span><input type="text" value={edit.status ?? ""} onChange={(event) => setEdit({...edit, status: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.title}</p>
          <p className="item__description">Project: {item.project}</p>
          <p className="item__description">Priority: {item.priority}</p>
          <p className="item__description">Due date: {item.due_date}</p>
          <p className="item__description">Status: {item.status}</p>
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
