import { useState } from "react";

export default function ExpenseForm({ onCreate }) {
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState(0);
  const [spent_on, setSpent_on] = useState("");
  const [category, setCategory] = useState("");
  const [payment_method, setPayment_method] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        description: description,
        amount: amount,
        spent_on: spent_on,
        category: category === "" ? null : Number(category),
        payment_method: payment_method === "" ? null : Number(payment_method),
    };
    setSaving(true);
    setError("");
      if (!String(description).trim()) {
        setError("A description is required.");
        return;
      }
      if (!String(amount).trim()) {
        setError("A amount is required.");
        return;
      }
      if (!String(spent_on).trim()) {
        setError("A spent on is required.");
        return;
      }
    try {
      await onCreate(payload);
      setDescription("");
      setAmount(0);
      setSpent_on("");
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
          <input type="text" value={description} onChange={(event) => setDescription(value)} />
        </label>
        <label className="field">
          <span>Amount</span>
          <input type="number" value={amount} onChange={(event) => setAmount(Number(value))} />
        </label>
        <label className="field">
          <span>Spent on</span>
          <input type="date" value={spent_on} onChange={(event) => setSpent_on(value)} />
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
