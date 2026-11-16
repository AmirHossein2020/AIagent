import { useState } from "react";

export default function ServiceForm({ onCreate }) {
  const [name, setName] = useState("");
  const [duration_minutes, setDuration_minutes] = useState(30);
  const [price, setPrice] = useState(0);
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
        duration_minutes: duration_minutes,
        price: price,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setName("");
      setDuration_minutes(30);
      setPrice(0);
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
          <span>Duration minutes</span>
          <input type="number" value={duration_minutes} onChange={(event) => setDuration_minutes(Number(event.target.value))} />
        </label>
        <label className="field">
          <span>Price</span>
          <input type="number" value={price} onChange={(event) => setPrice(Number(event.target.value))} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
