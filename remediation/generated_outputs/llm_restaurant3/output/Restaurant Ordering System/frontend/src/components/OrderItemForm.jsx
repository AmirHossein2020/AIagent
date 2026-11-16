import { useState } from "react";

export default function OrderItemForm({ onCreate }) {
  const [order, setOrder] = useState("");
  const [menu_item, setMenu_item] = useState("");
  const [quantity, setQuantity] = useState(0);
  const [unit_price, setUnit_price] = useState(0);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
      if (!String(quantity).trim()) {
        setError("A quantity is required.");
        return;
      }
      if (!String(unit_price).trim()) {
        setError("A unit price is required.");
        return;
      }
    const payload = {
        order: order === "" ? null : Number(order),
        menu_item: menu_item === "" ? null : Number(menu_item),
        quantity: quantity,
        unit_price: unit_price,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setQuantity(0);
      setUnit_price(0);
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
          <span>Menu item (MenuItem id)</span>
          <input type="number" value={menu_item} placeholder="ID of an existing menu_item" onChange={(event) => setMenu_item(event.target.value)} />
        </label>
        <label className="field">
          <span>Quantity</span>
          <input type="number" value={quantity} onChange={(event) => setQuantity(Number(event.target.value))} />
        </label>
        <label className="field">
          <span>Unit price</span>
          <input type="number" value={unit_price} onChange={(event) => setUnit_price(Number(event.target.value))} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
