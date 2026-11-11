import { useState } from "react";

export default function OrderForm({ onCreate }) {
  const [customer, setCustomer] = useState("");
  const [status, setStatus] = useState('pending');
  const [order_date, setOrder_date] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        customer: customer === "" ? null : Number(customer),
        status: status,
        order_date: order_date,
    };
    setSaving(true);
    setError("");
      if (!String(status).trim()) {
        setError("A status is required.");
        return;
      }
      if (!String(order_date).trim()) {
        setError("A order date is required.");
        return;
      }
    try {
      await onCreate(payload);
      setStatus('pending');
      setOrder_date("");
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
            <option key="pending" value="pending">pending</option>
            <option key="preparing" value="preparing">preparing</option>
            <option key="ready" value="ready">ready</option>
            <option key="completed" value="completed">completed</option>
            <option key="cancelled" value="cancelled">cancelled</option>
          </select>
        </label>
        <label className="field">
          <span>Order date</span>
          <input type="datetime-local" value={order_date} onChange={(event) => setOrder_date(value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
