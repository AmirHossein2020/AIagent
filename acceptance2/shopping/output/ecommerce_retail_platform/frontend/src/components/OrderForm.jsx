import { useState } from "react";

export default function OrderForm({ onCreate }) {
  const [total_amount, setTotal_amount] = useState(0);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        total_amount: total_amount,
    };
    setSaving(true);
    setError("");
      if (!String(total_amount).trim()) {
        setError("A total amount is required.");
        return;
      }
    try {
      await onCreate(payload);
      setTotal_amount(0);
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
          <span>Total amount</span>
          <input type="number" value={total_amount} onChange={(event) => setTotal_amount(Number(value))} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
