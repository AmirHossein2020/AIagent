import { useEffect, useState } from "react";

import {
  ApiError,
  createOrder,
  listOrder,
  updateOrder,
  transitionOrderShip,
  type Order,
  type OrderInput,
} from "../api/client";

const empty: OrderInput = {
  name: "",
  quantity: 0,
  note: "",
  customer_id: 0,
};

export function OrderPage() {
  const [rows, setRows] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState<OrderInput>(empty);
  const [editing, setEditing] = useState<number | null>(null);

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      const data = await listOrder(1, 25);
      setRows(data.results);
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "The list could not be loaded.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    try {
      if (editing === null) {
        await createOrder(form);
        setNotice("Saved.");
      } else {
        await updateOrder(editing, form);
        setNotice("Updated.");
      }
      setForm(empty);
      setEditing(null);
      await refresh();
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "The change was not saved.");
    }
  }

  async function runTransition(id: number, run: (id: number) => Promise<unknown>) {
    setError(null);
    setNotice(null);
    try {
      await run(id);
      setNotice("Transition applied.");
      await refresh();
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "The transition was refused.");
    }
  }

  return (
    <section aria-labelledby="order-heading" className="panel">
      <h2 id="order-heading">Order</h2>
      {error && <p role="alert" className="error">{error}</p>}
      {notice && <p role="status" className="notice">{notice}</p>}
      {loading ? (
        <p data-testid="loading">Loading…</p>
      ) : rows.length === 0 ? (
        <p data-testid="empty">No order records yet.</p>
      ) : (
        <ul className="rows">
          {rows.map((row) => (
            <li key={row.id}>
              <span># {row.id}</span>
              <span>{row.name}</span>
              <span>{row.quantity}</span>
              <span>{row.status}</span>
              <span>{row.owner}</span>
              {row.status && <span className="badge">{row.status}</span>}
              <button
                type="button"
                onClick={() => {
                  setEditing(row.id);
                  setForm({
                    name: row.name as string,
                    quantity: row.quantity as number,
                    note: row.note as string,
                    customer_id: Number(row.customer_id ?? 0),
                  });
                }}
              >
                Edit
              </button>
              <button
                type="button"
                onClick={() => void runTransition(row.id, transitionOrderShip)}
              >
                Ship
              </button>
            </li>
          ))}
        </ul>
      )}

      <form onSubmit={submit} className="form">
        <h3>{editing === null ? "New record" : `Edit #${editing}`}</h3>
        <label>
          Name
          <input type="text" required value={form.name ?? ""}
            onChange={(event) => setForm({ ...form, name: event.target.value })} />
        </label>
        <label>
          Quantity
          <input type="number" step="1" required value={form.quantity ?? 0}
            onChange={(event) => setForm({ ...form, quantity: Number(event.target.value) })} />
        </label>
        <label>
          Note
          <textarea value={form.note ?? ""}
            onChange={(event) => setForm({ ...form, note: event.target.value })} />
        </label>
        <label>
          Customer id
          <input type="number" required value={form.customer_id || 0}
            onChange={(event) => setForm({ ...form, customer_id: Number(event.target.value) })} />
        </label>
        <button type="submit">{editing === null ? "Create" : "Save"}</button>
      </form>
    </section>
  );
}
