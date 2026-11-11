import { useState } from "react";

export default function ServiceForm({ onCreate }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        name: name,
        description: description,
    };
    setSaving(true);
    setError("");
      if (!String(name).trim()) {
        setError("A name is required.");
        return;
      }
      if (!String(description).trim()) {
        setError("A description is required.");
        return;
      }
    try {
      await onCreate(payload);
      setName("");
      setDescription("");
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
          <input type="text" value={name} onChange={(event) => setName(value)} />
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
