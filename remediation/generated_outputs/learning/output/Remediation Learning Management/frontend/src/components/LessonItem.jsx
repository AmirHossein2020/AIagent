import { useState } from "react";

export default function LessonItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({course: item.course ?? 0, title: item.title ?? "", position: item.position ?? 1});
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

            <label className="field"><span>Course</span><input type="number" value={edit.course ?? ""} onChange={(event) => setEdit({...edit, course: event.target.value})} /></label>

            <label className="field"><span>Title</span><input type="text" value={edit.title ?? ""} onChange={(event) => setEdit({...edit, title: event.target.value})} /></label>

            <label className="field"><span>Position</span><input type="number" value={edit.position ?? ""} onChange={(event) => setEdit({...edit, position: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.title}</p>
          <p className="item__description">Course: {item.course}</p>
          <p className="item__description">Position: {item.position}</p>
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
