import { useState } from "react";

export default function ExpenseForm({ onCreate }) {
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState(0);
  const [spent_date, setSpent_date] = useState("");
  const [recorded_at, setRecorded_at] = useState("");
  const [category, setCategory] = useState("");
  const [payment_method, setPayment_method] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
      if (!String(description).trim()) {
        setError("A description is required.");
        return;
      }
      if (!String(amount).trim()) {
        setError("A amount is required.");
        return;
      }
      if (!String(spent_date).trim()) {
        setError("A spent date is required.");
        return;
      }
      if (!String(recorded_at).trim()) {
        setError("A recorded at is required.");
        return;
      }
    const payload = {
        description: description,
        amount: amount,
        spent_date: spent_date,
        recorded_at: recorded_at,
        category: category === "" ? null : Number(category),
        payment_method: payment_method === "" ? null : Number(payment_method),
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setDescription("");
      setAmount(0);
      setSpent_date("");
      setRecorded_at("");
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
          <span>Description</span>
          <textarea value={description} onChange={(event) => setDescription(event.target.value)} />
        </label>
        <label className="field">
          <span>Amount</span>
          <input type="number" value={amount} onChange={(event) => setAmount(Number(event.target.value))} />
        </label>
        <label className="field">
          <span>Spent date</span>
          <input type="date" value={spent_date} onChange={(event) => setSpent_date(event.target.value)} />
        </label>
        <label className="field">
          <span>Recorded at</span>
          <input type="datetime-local" value={recorded_at} onChange={(event) => setRecorded_at(event.target.value)} />
        </label>
        <label className="field">
          <span>Category (Category id)</span>
          <input type="number" value={category} placeholder="ID of an existing category" onChange={(event) => setCategory(event.target.value)} />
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
