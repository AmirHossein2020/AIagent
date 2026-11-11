import { useState } from "react";

export default function OrderForm({ onCreate }) {
  const [customer, setCustomer] = useState("");
  const [status, setStatus] = useState('open');
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        customer: customer === "" ? null : Number(customer),
        status: status,
    };
    setSaving(true);
    setError("");
      if (!String(status).trim()) {
        setError("A status is required.");
        return;
      }
    try {
      await onCreate(payload);
      setStatus('open');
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
          <span>Customer (Customer id)</span>
          <input type="number" value={customer} placeholder="ID of an existing customer" onChange={(event) => setCustomer(event.target.value)} />
        </label>
        <label className="field">
          <span>Status</span>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option key="open" value="open">open</option>
            <option key="completed" value="completed">completed</option>
          </select>
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
