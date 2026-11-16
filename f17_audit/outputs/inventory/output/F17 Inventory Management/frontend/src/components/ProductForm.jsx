import { useState } from "react";

export default function ProductForm({ onCreate }) {
  const [sku, setSku] = useState("");
  const [price, setPrice] = useState(0);
  const [quantity, setQuantity] = useState(0);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
      if (!String(sku).trim()) {
        setError("A sku is required.");
        return;
      }
      if (!String(price).trim()) {
        setError("A price is required.");
        return;
      }
      if (!String(quantity).trim()) {
        setError("A quantity is required.");
        return;
      }
    const payload = {
        sku: sku,
        price: price,
        quantity: quantity,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setSku("");
      setPrice(0);
      setQuantity(0);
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
          <span>Sku</span>
          <input type="text" value={sku} onChange={(event) => setSku(event.target.value)} />
        </label>
        <label className="field">
          <span>Price</span>
          <input type="number" value={price} onChange={(event) => setPrice(Number(event.target.value))} />
        </label>
        <label className="field">
          <span>Quantity</span>
          <input type="number" value={quantity} onChange={(event) => setQuantity(Number(event.target.value))} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
