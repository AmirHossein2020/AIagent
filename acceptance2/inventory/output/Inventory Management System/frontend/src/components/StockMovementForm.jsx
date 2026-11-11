import { useState } from "react";

export default function StockMovementForm({ onCreate }) {
  const [product, setProduct] = useState("");
  const [supplier, setSupplier] = useState("");
  const [quantity, setQuantity] = useState(0);
  const [movement_type, setMovement_type] = useState('in');
  const [timestamp, setTimestamp] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        product: product === "" ? null : Number(product),
        supplier: supplier === "" ? null : Number(supplier),
        quantity: quantity,
        movement_type: movement_type,
        timestamp: timestamp,
    };
    setSaving(true);
    setError("");
      if (!String(quantity).trim()) {
        setError("A quantity is required.");
        return;
      }
      if (!String(movement_type).trim()) {
        setError("A movement type is required.");
        return;
      }
      if (!String(timestamp).trim()) {
        setError("A timestamp is required.");
        return;
      }
    try {
      await onCreate(payload);
      setQuantity(0);
      setMovement_type('in');
      setTimestamp("");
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
          <span>Product (Product id)</span>
          <input type="number" value={product} placeholder="ID of an existing product" onChange={(event) => setProduct(event.target.value)} />
        </label>
        <label className="field">
          <span>Supplier (Supplier id)</span>
          <input type="number" value={supplier} placeholder="ID of an existing supplier" onChange={(event) => setSupplier(event.target.value)} />
        </label>
        <label className="field">
          <span>Quantity</span>
          <input type="number" value={quantity} onChange={(event) => setQuantity(Number(value))} />
        </label>
        <label className="field">
          <span>Movement type</span>
          <select value={movement_type} onChange={(event) => setMovement_type(event.target.value)}>
            <option key="in" value="in">in</option>
            <option key="out" value="out">out</option>
          </select>
        </label>
        <label className="field">
          <span>Timestamp</span>
          <input type="datetime-local" value={timestamp} onChange={(event) => setTimestamp(value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
