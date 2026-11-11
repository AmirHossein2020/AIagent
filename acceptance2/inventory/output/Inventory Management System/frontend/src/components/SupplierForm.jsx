import { useState } from "react";

export default function SupplierForm({ onCreate }) {
  const [name, setName] = useState("");
  const [contact_info, setContact_info] = useState('');
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        name: name,
        contact_info: contact_info,
    };
    setSaving(true);
    setError("");
      if (!String(name).trim()) {
        setError("A name is required.");
        return;
      }
    try {
      await onCreate(payload);
      setName("");
      setContact_info('');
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
          <span>Contact info</span>
          <textarea value={contact_info} onChange={(event) => setContact_info(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
