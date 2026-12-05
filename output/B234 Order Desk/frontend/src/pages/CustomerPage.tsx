import { useEffect, useState } from "react";

import {
  ApiError,
  createCustomer,
  listCustomer,
  type Customer,
  type CustomerInput,
} from "../api/client";

const empty: CustomerInput = {
  name: "",
};

export function CustomerPage() {
  const [rows, setRows] = useState<Customer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState<CustomerInput>(empty);
  const [editing, setEditing] = useState<number | null>(null);

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      const data = await listCustomer(1, 25);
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
        await createCustomer(form);
        setNotice("Saved.");
      } else {
      }
      setForm(empty);
      setEditing(null);
      await refresh();
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "The change was not saved.");
    }
  }

  return (
    <section aria-labelledby="customer-heading" className="panel">
      <h2 id="customer-heading">Customer</h2>
      {error && <p role="alert" className="error">{error}</p>}
      {notice && <p role="status" className="notice">{notice}</p>}
      {loading ? (
        <p data-testid="loading">Loading…</p>
      ) : rows.length === 0 ? (
        <p data-testid="empty">No customer records yet.</p>
      ) : (
        <ul className="rows">
          {rows.map((row) => (
            <li key={row.id}>
              <span># {row.id}</span>
              <span>{row.name}</span>
              <span>{row.owner}</span>
              <span>{row.tenant}</span>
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
        <button type="submit">{editing === null ? "Create" : "Save"}</button>
      </form>
    </section>
  );
}
