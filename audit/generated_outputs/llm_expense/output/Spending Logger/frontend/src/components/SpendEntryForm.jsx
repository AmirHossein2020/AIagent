import { useState } from "react";

export default function SpendEntryForm({ onCreate }) {
  const [amount, setAmount] = useState(0);
  const [occurred_at, setOccurred_at] = useState("");
  const [spend_type, setSpend_type] = useState("");
  const [payment_method, setPayment_method] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        amount: amount,
        occurred_at: occurred_at,
        spend_type: spend_type === "" ? null : Number(spend_type),
        payment_method: payment_method === "" ? null : Number(payment_method),
    };
    setSaving(true);
    setError("");
      if (!String(amount).trim()) {
        setError("A amount is required.");
        return;
      }
      if (!String(occurred_at).trim()) {
        setError("A occurred at is required.");
        return;
      }
    try {
      await onCreate(payload);
      setAmount(0);
      setOccurred_at("");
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
          <span>Amount</span>
          <input type="number" value={amount} onChange={(event) => setAmount(Number(value))} />
        </label>
        <label className="field">
          <span>Occurred at</span>
          <input type="datetime-local" value={occurred_at} onChange={(event) => setOccurred_at(value)} />
        </label>
        <label className="field">
          <span>Spend type (SpendType id)</span>
          <input type="number" value={spend_type} placeholder="ID of an existing spend_type" onChange={(event) => setSpend_type(event.target.value)} />
        </label>
        <label className="field">
          <span>Payment method (PaymentMethod id)</span>
          <input type="number" value={payment_method} placeholder="ID of an existing payment_method" onChange={(event) => setPayment_method(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
