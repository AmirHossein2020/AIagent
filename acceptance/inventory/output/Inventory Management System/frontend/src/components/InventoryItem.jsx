import { useState } from "react";

export default function InventoryItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(item.title);
  const [description, setDescription] = useState(item.description ?? "");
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
    const trimmed = title.trim();
    if (!trimmed) {
      setError("A title is required.");
      return;
    }
    await run(async () => {
      await onUpdate(item, { title: trimmed, description: description.trim() });
      setEditing(false);
    });
  }

  return (
    <li className={`item ${item.completed ? "item--completed" : ""}`}>
      {editing ? (
        <form className="item__edit" onSubmit={handleSave}>
          <input type="text" value={title} onChange={(event) => setTitle(event.target.value)} />
          <input type="text" value={description} onChange={(event) => setDescription(event.target.value)} />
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
              checked={item.completed}
              disabled={busy}
              onChange={() => run(() => onToggle(item))}
              aria-label={`Mark ${item.title} as ${item.completed ? "active" : "completed"}`}
            />
          </label>
          <div className="item__text">
            <p className="item__title">{item.title}</p>
            {item.description ? <p className="item__description">{item.description}</p> : null}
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
