import { useState } from "react";

export default function OrderForm({ onCreate }) {
  const [customer, setCustomer] = useState("");
  const [status, setStatus] = useState('open');
  const [placed_at, setPlaced_at] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    const payload = {
        customer: customer === "" ? null : Number(customer),
        status: status,
        placed_at: placed_at,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setStatus('open');
      setPlaced_at("");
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
            <option key="preparing" value="preparing">preparing</option>
            <option key="served" value="served">served</option>
            <option key="paid" value="paid">paid</option>
          </select>
        </label>
        <label className="field">
          <span>Placed at</span>
          <input type="datetime-local" value={placed_at} onChange={(event) => setPlaced_at(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
