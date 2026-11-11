import { useState } from "react";

export default function LoanItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({book: item.book ?? 0, member: item.member ?? 0, due_date: item.due_date ?? "", returned_date: item.returned_date ?? ""});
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

            <label className="field"><span>Book</span><input type="number" value={edit.book ?? ""} onChange={(event) => setEdit({...edit, book: event.target.value})} /></label>

            <label className="field"><span>Member</span><input type="number" value={edit.member ?? ""} onChange={(event) => setEdit({...edit, member: event.target.value})} /></label>

            <label className="field"><span>Due date</span><input type="date" value={edit.due_date ?? ""} onChange={(event) => setEdit({...edit, due_date: event.target.value})} /></label>

            <label className="field"><span>Returned date</span><input type="date" value={edit.returned_date ?? ""} onChange={(event) => setEdit({...edit, returned_date: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.id}</p>
          <p className="item__description">Book: {item.book}</p>
          <p className="item__description">Member: {item.member}</p>
          <p className="item__description">Due date: {item.due_date}</p>
          <p className="item__description">Returned date: {item.returned_date}</p>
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
