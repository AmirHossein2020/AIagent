import { useState } from "react";

export default function CustomerForm({ onCreate }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        name: name,
        email: email,
        phone: phone,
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
      setEmail("");
      setPhone("");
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
          <span>Email</span>
          <input type="text" value={email} onChange={(event) => setEmail(value)} />
        </label>
        <label className="field">
          <span>Phone</span>
          <input type="text" value={phone} onChange={(event) => setPhone(value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
