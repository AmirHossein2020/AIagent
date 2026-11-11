import { useState } from "react";

export default function BookItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({title: item.title ?? "", publication_date: item.publication_date ?? "", isbn: item.isbn ?? ""});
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

            <label className="field"><span>Publication date</span><input type="date" value={edit.publication_date ?? ""} onChange={(event) => setEdit({...edit, publication_date: event.target.value})} /></label>

            <label className="field"><span>Isbn</span><input type="text" value={edit.isbn ?? ""} onChange={(event) => setEdit({...edit, isbn: event.target.value})} /></label>
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <div className="item__text">
            <p className="item__title">{item.title}</p>
          <p className="item__description">Publication date: {item.publication_date}</p>
          <p className="item__description">Isbn: {item.isbn}</p>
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
