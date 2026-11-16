import { useState } from "react";

export default function MenuItemForm({ onCreate }) {
  const [name, setName] = useState("");
  const [price, setPrice] = useState(0);
  const [category, setCategory] = useState("");
  const [available, setAvailable] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
      if (!String(name).trim()) {
        setError("A name is required.");
        return;
      }
      if (!String(price).trim()) {
        setError("A price is required.");
        return;
      }
    const payload = {
        name: name,
        price: price,
        category: category === "" ? null : Number(category),
        available: available,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setName("");
      setPrice(0);
      setAvailable(true);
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
          <span>Name</span>
          <input type="text" value={name} onChange={(event) => setName(event.target.value)} />
        </label>
        <label className="field">
          <span>Price</span>
          <input type="number" value={price} onChange={(event) => setPrice(Number(event.target.value))} />
        </label>
        <label className="field">
          <span>Category (Category id)</span>
          <input type="number" value={category} placeholder="ID of an existing category" onChange={(event) => setCategory(event.target.value)} />
        </label>
        <label className="field field--inline">
          <span>Available</span>
          <input type="checkbox" checked={available} onChange={(event) => setAvailable(event.target.checked)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
