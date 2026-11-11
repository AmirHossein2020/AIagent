import { useState } from "react";

export default function OrderItemForm({ onCreate }) {
  const [order, setOrder] = useState("");
  const [product, setProduct] = useState("");
  const [quantity, setQuantity] = useState(1);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        order: order === "" ? null : Number(order),
        product: product === "" ? null : Number(product),
        quantity: quantity,
    };
    setSaving(true);
    setError("");
    try {
      await onCreate(payload);
      setQuantity(1);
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
          <span>Order (Order id)</span>
          <input type="number" value={order} placeholder="ID of an existing order" onChange={(event) => setOrder(event.target.value)} />
        </label>
        <label className="field">
          <span>Product (Product id)</span>
          <input type="number" value={product} placeholder="ID of an existing product" onChange={(event) => setProduct(event.target.value)} />
        </label>
        <label className="field">
          <span>Quantity</span>
          <input type="number" value={quantity} onChange={(event) => setQuantity(Number(value))} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
