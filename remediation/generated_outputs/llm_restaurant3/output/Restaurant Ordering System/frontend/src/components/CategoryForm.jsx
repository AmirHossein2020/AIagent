import { useState } from "react";

export default function CategoryForm({ onCreate }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState('');
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
      if (!String(name).trim()) {
        setError("A name is required.");
        return;
      }
    const payload = {
        name: name,
        description: description,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setName("");
      setDescription('');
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
          <span>Name</span>
          <input type="text" value={name} onChange={(event) => setName(event.target.value)} />
        </label>
        <label className="field">
          <span>Description</span>
          <textarea value={description} onChange={(event) => setDescription(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
