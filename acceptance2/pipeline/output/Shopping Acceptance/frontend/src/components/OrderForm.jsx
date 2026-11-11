import { useState } from "react";

export default function OrderForm({ onCreate }) {
  const [customer_name, setCustomer_name] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        customer_name: customer_name,
    };
    setSaving(true);
    setError("");
      if (!String(customer_name).trim()) {
        setError("A customer name is required.");
        return;
      }
    try {
      await onCreate(payload);
      setCustomer_name("");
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
          <span>Customer name</span>
          <input type="text" value={customer_name} onChange={(event) => setCustomer_name(value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
