import { useState } from "react";

export default function TaskForm({ onCreate }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState('');
  const [completed, setCompleted] = useState(false);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        title: title,
        description: description,
        completed: completed,
    };
    setSaving(true);
    setError("");
      if (!String(title).trim()) {
        setError("A title is required.");
        return;
      }
      if (!String(completed).trim()) {
        setError("A completed is required.");
        return;
      }
    try {
      await onCreate(payload);
      setTitle("");
      setDescription('');
      setCompleted(false);
    } catch (submitError) {
      setError(submitError.message || "Could not save the record.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="item-form" onSubmit={handleSubmit}>
      <div className="item-form__fields">
        <label className="field">
          <span>Title</span>
          <input type="text" value={title} onChange={(event) => setTitle(value)} />
        </label>
        <label className="field">
          <span>Description</span>
          <textarea value={description} onChange={(event) => setDescription(event.target.value)} />
        </label>
        <label className="field field--inline">
          <span>Completed</span>
          <input type="checkbox" checked={completed} onChange={(event) => setCompleted(event.target.checked)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
