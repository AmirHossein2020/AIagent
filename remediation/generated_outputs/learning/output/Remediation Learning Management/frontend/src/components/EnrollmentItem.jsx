import { useState } from "react";

export default function EnrollmentItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({course: item.course ?? 0, student: item.student ?? 0, status: item.status ?? 'active', enrolled_at: item.enrolled_at ?? ""});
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

            <label className="field"><span>Student</span><input type="number" value={edit.student ?? ""} onChange={(event) => setEdit({...edit, student: event.target.value})} /></label>

            <label className="field"><span>Status</span><input type="text" value={edit.status ?? ""} onChange={(event) => setEdit({...edit, status: event.target.value})} /></label>

            <label className="field"><span>Enrolled at</span><input type="text" value={edit.enrolled_at ?? ""} onChange={(event) => setEdit({...edit, enrolled_at: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.status}</p>
          <p className="item__description">Course: {item.course}</p>
          <p className="item__description">Student: {item.student}</p>
          <p className="item__description">Status: {item.status}</p>
          <p className="item__description">Enrolled at: {item.enrolled_at}</p>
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
