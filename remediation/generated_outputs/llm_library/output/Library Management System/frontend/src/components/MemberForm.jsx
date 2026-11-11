import { useState } from "react";

export default function MemberForm({ onCreate }) {
  const [name, setName] = useState("");
  const [membership_date, setMembership_date] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        name: name,
        membership_date: membership_date,
    };
    setSaving(true);
    setError("");
      if (!String(name).trim()) {
        setError("A name is required.");
        return;
      }
      if (!String(membership_date).trim()) {
        setError("A membership date is required.");
        return;
      }
    try {
      await onCreate(payload);
      setName("");
      setMembership_date("");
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
          <span>Membership date</span>
          <input type="date" value={membership_date} onChange={(event) => setMembership_date(value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
