import { useState } from "react";

export default function LoanList({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({book: item.book ?? 0, member: item.member ?? 0, borrowed_at: item.borrowed_at ?? "", due_at: item.due_at ?? "", returned_at: item.returned_at ?? ""});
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

            <label className="field"><span>Borrowed at</span><input type="text" value={edit.borrowed_at ?? ""} onChange={(event) => setEdit({...edit, borrowed_at: event.target.value})} /></label>

            <label className="field"><span>Due at</span><input type="text" value={edit.due_at ?? ""} onChange={(event) => setEdit({...edit, due_at: event.target.value})} /></label>

            <label className="field"><span>Returned at</span><input type="text" value={edit.returned_at ?? ""} onChange={(event) => setEdit({...edit, returned_at: event.target.value})} /></label>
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
          <p className="item__description">Borrowed at: {item.borrowed_at}</p>
          <p className="item__description">Due at: {item.due_at}</p>
          <p className="item__description">Returned at: {item.returned_at}</p>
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
