import { useState } from "react";

export default function CartForm({ onCreate }) {
  const [is_active, setIs_active] = useState(false);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        is_active: is_active,
    };
    setSaving(true);
    setError("");
      if (!String(is_active).trim()) {
        setError("A is active is required.");
        return;
      }
    try {
      await onCreate(payload);
      setIs_active(false);
    } catch (submitError) {
      setError(submitError.message || "Could not save the record.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="item-form" onSubmit={handleSubmit}>
      <div className="item-form__fields">
        <label className="field field--inline">
          <span>Is active</span>
          <input type="checkbox" checked={is_active} onChange={(event) => setIs_active(event.target.checked)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
