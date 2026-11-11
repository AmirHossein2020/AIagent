import { useState } from "react";

export default function AppointmentList({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({start_time: item.start_time ?? "", end_time: item.end_time ?? "", status: item.status ?? 'pending', service: item.service ?? "", staff_member: item.staff_member ?? "", customer: item.customer ?? ""});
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

            <label className="field"><span>Start time</span><input type="text" value={edit.start_time ?? ""} onChange={(event) => setEdit({...edit, start_time: event.target.value})} /></label>

            <label className="field"><span>End time</span><input type="text" value={edit.end_time ?? ""} onChange={(event) => setEdit({...edit, end_time: event.target.value})} /></label>

            <label className="field"><span>Status</span><input type="text" value={edit.status ?? ""} onChange={(event) => setEdit({...edit, status: event.target.value})} /></label>

            <label className="field"><span>Service</span><input type="number" value={edit.service ?? ""} onChange={(event) => setEdit({...edit, service: event.target.value})} /></label>

            <label className="field"><span>Staff member</span><input type="number" value={edit.staff_member ?? ""} onChange={(event) => setEdit({...edit, staff_member: event.target.value})} /></label>

            <label className="field"><span>Customer</span><input type="number" value={edit.customer ?? ""} onChange={(event) => setEdit({...edit, customer: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.status}</p>
          <p className="item__description">Start time: {item.start_time}</p>
          <p className="item__description">End time: {item.end_time}</p>
          <p className="item__description">Status: {item.status}</p>
          <p className="item__description">Service: {item.service}</p>
          <p className="item__description">Staff member: {item.staff_member}</p>
          <p className="item__description">Customer: {item.customer}</p>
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
