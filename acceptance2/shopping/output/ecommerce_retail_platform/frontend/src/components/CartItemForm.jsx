import { useState } from "react";

export default function CartItemForm({ onCreate }) {
  const [cart, setCart] = useState("");
  const [product, setProduct] = useState("");
  const [quantity, setQuantity] = useState(0);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        cart: cart === "" ? null : Number(cart),
        product: product === "" ? null : Number(product),
        quantity: quantity,
    };
    setSaving(true);
    setError("");
      if (!String(quantity).trim()) {
        setError("A quantity is required.");
        return;
      }
    try {
      await onCreate(payload);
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
          <span>Cart (Cart id)</span>
          <input type="number" value={cart} placeholder="ID of an existing cart" onChange={(event) => setCart(event.target.value)} />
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
