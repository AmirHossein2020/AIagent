import { useState } from "react";

export default function InventoryForm({ onCreate }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) {
      setError("A title is required.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      await onCreate({ title: trimmed, description: description.trim() });
      setTitle("");
      setDescription("");
    } catch (submitError) {
      setError(submitError.message || "Could not save the item.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="item-form" onSubmit={handleSubmit}>
      <div className="item-form__fields">
        <label className="field">
          <span>Title</span>
          <input
            type="text"
            value={title}
            placeholder="What needs to be done?"
            onChange={(event) => setTitle(event.target.value)}
          />
        </label>
        <label className="field">
          <span>Details (optional)</span>
          <input
            type="text"
            value={description}
            placeholder="Add a short note"
            onChange={(event) => setDescription(event.target.value)}
          />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
