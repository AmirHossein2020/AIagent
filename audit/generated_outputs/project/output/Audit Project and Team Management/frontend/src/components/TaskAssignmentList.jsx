import { useState } from "react";

export default function TaskAssignmentList({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({task: item.task ?? 0, team_member: item.team_member ?? 0, assigned_at: item.assigned_at ?? ""});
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

            <label className="field"><span>Task</span><input type="number" value={edit.task ?? ""} onChange={(event) => setEdit({...edit, task: event.target.value})} /></label>

            <label className="field"><span>Team member</span><input type="number" value={edit.team_member ?? ""} onChange={(event) => setEdit({...edit, team_member: event.target.value})} /></label>

            <label className="field"><span>Assigned at</span><input type="text" value={edit.assigned_at ?? ""} onChange={(event) => setEdit({...edit, assigned_at: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.id}</p>
          <p className="item__description">Task: {item.task}</p>
          <p className="item__description">Team member: {item.team_member}</p>
          <p className="item__description">Assigned at: {item.assigned_at}</p>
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
