import { useEffect, useState } from "react";

import "./App.css";
import {
  listExpenses,
  createExpense,
  updateExpense,
  deleteExpense,
  listCategories,
  createCategory,
  updateCategory,
  deleteCategory,
  listPaymentMethods,
  createPaymentMethod,
  updatePaymentMethod,
  deletePaymentMethod,
} from "./api.js";
import ExpensePage from "./pages/ExpensePage.jsx";
import CategoryPage from "./pages/CategoryPage.jsx";
import PaymentMethodPage from "./pages/PaymentMethodPage.jsx";

const loaders = {
  expense: listExpenses,
  category: listCategories,
  payment_method: listPaymentMethods,
};

const creators = {
  expense: createExpense,
  category: createCategory,
  payment_method: createPaymentMethod,
};

const updaters = {
  expense: updateExpense,
  category: updateCategory,
  payment_method: updatePaymentMethod,
};

const deleters = {
  expense: deleteExpense,
  category: deleteCategory,
  payment_method: deletePaymentMethod,
};

const resourceNames = ["expense", "category", "payment_method"];

export default function App() {
  const [active, setActive] = useState("expense");
  const [items, setItems] = useState({ expense: [], category: [], payment_method: [] });
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    Promise.all(
      resourceNames.map((name) =>
        loaders[name]().then((data) => [name, Array.isArray(data) ? data : data.results ?? []])
      )
    )
      .then((entries) => {
        if (alive) {
          setItems((current) => ({ ...current, ...Object.fromEntries(entries) }));
        }
      })
      .catch((loadError) => {
        if (alive) {
          setError(loadError.message || "Could not load records from the API.");
        }
      });
    return () => {
      alive = false;
    };
  }, []);

  async function handleCreate(resource, payload) {
    const created = await creators[resource](payload);
    setItems((current) => ({ ...current, [resource]: [created, ...current[resource]] }));
  }

  async function handleUpdate(resource, record, payload) {
    const updated = await updaters[resource](record.id, payload);
    setItems((current) => ({
      ...current,
      [resource]: current[resource].map((entry) => (entry.id === updated.id ? updated : entry)),
    }));
  }

  async function handleDelete(resource, record) {
    await deleters[resource](record.id);
    setItems((current) => ({
      ...current,
      [resource]: current[resource].filter((entry) => entry.id !== record.id),
    }));
  }



  return (
    <main className="app">
      <header className="app__header">
        <h1>ExpenseTracker</h1>
        <p className="app__subtitle">Manage expense, category, payment method in one place.</p>
        <nav className="tabs">
          <button
            key="expense"
            type="button"
            className={`tab ${active === "expense" ? "tab--active" : ""}`}
            onClick={() => setActive("expense")}
          >
            Expenses
          </button>
          <button
            key="category"
            type="button"
            className={`tab ${active === "category" ? "tab--active" : ""}`}
            onClick={() => setActive("category")}
          >
            Categories
          </button>
          <button
            key="payment_method"
            type="button"
            className={`tab ${active === "payment_method" ? "tab--active" : ""}`}
            onClick={() => setActive("payment_method")}
          >
            Payment_methods
          </button>
        </nav>
      </header>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
        {active === "expense" ? (
          <ExpensePage
            items={items.expense}
            onCreate={(payload) => handleCreate("expense", payload)}
            onUpdate={(record, payload) => handleUpdate("expense", record, payload)}
            onDelete={(record) => handleDelete("expense", record)}
          />
        ) : null}
        {active === "category" ? (
          <CategoryPage
            items={items.category}
            onCreate={(payload) => handleCreate("category", payload)}
            onUpdate={(record, payload) => handleUpdate("category", record, payload)}
            onDelete={(record) => handleDelete("category", record)}
          />
        ) : null}
        {active === "payment_method" ? (
          <PaymentMethodPage
            items={items.payment_method}
            onCreate={(payload) => handleCreate("payment_method", payload)}
            onUpdate={(record, payload) => handleUpdate("payment_method", record, payload)}
            onDelete={(record) => handleDelete("payment_method", record)}
          />
        ) : null}
    </main>
  );
}
