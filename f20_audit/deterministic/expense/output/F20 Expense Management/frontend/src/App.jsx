import { useState } from "react";

import "./App.css";
import { APP_SUBTITLE, PAGE_LABELS } from "./appConfig.js";
import { useResources } from "./crud.js";
import {
  listCategories,
  createCategory,
  updateCategory,
  deleteCategory,
  listPaymentMethods,
  createPaymentMethod,
  updatePaymentMethod,
  deletePaymentMethod,
  listExpenses,
  createExpense,
  updateExpense,
  deleteExpense,
} from "./api.js";
import CategoryPage from "./pages/CategoryPage.jsx";
import PaymentMethodPage from "./pages/PaymentMethodPage.jsx";
import ExpensePage from "./pages/ExpensePage.jsx";

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
// The page labels and subtitle come from ./appConfig.js, so application copy
// can change without a second shell implementation.
const resources = {
  category: { list: listCategories, create: createCategory, update: updateCategory, remove: deleteCategory },
  payment_method: { list: listPaymentMethods, create: createPaymentMethod, update: updatePaymentMethod, remove: deletePaymentMethod },
  expense: { list: listExpenses, create: createExpense, update: updateExpense, remove: deleteExpense },
};

export default function App() {
  const [active, setActive] = useState("category");
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <header className="app__header">
        <h1>F20 Expense Management</h1>
        <p className="app__subtitle">
          {APP_SUBTITLE || "Manage category, payment method, expense in one place."}
        </p>
        <nav className="tabs" aria-label="Sections">
          <button
            key="category"
            type="button"
            className={`tab ${active === "category" ? "tab--active" : ""}`}
            aria-current={active === "category" ? "page" : undefined}
            onClick={() => setActive("category")}
          >
            {PAGE_LABELS["category"] ?? "Categories"}
          </button>
          <button
            key="payment_method"
            type="button"
            className={`tab ${active === "payment_method" ? "tab--active" : ""}`}
            aria-current={active === "payment_method" ? "page" : undefined}
            onClick={() => setActive("payment_method")}
          >
            {PAGE_LABELS["payment_method"] ?? "Payment_methods"}
          </button>
          <button
            key="expense"
            type="button"
            className={`tab ${active === "expense" ? "tab--active" : ""}`}
            aria-current={active === "expense" ? "page" : undefined}
            onClick={() => setActive("expense")}
          >
            {PAGE_LABELS["expense"] ?? "Expenses"}
          </button>
        </nav>
      </header>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
        {active === "category" ? (
          <CategoryPage
            items={items.category}
            onCreate={(payload) => create("category", payload)}
            onUpdate={(record, changes) => update("category", record, changes)}
            onDelete={(record) => remove("category", record)}
          />
        ) : null}
        {active === "payment_method" ? (
          <PaymentMethodPage
            items={items.payment_method}
            onCreate={(payload) => create("payment_method", payload)}
            onUpdate={(record, changes) => update("payment_method", record, changes)}
            onDelete={(record) => remove("payment_method", record)}
          />
        ) : null}
        {active === "expense" ? (
          <ExpensePage
            items={items.expense}
            onCreate={(payload) => create("expense", payload)}
            onUpdate={(record, changes) => update("expense", record, changes)}
            onDelete={(record) => remove("expense", record)}
          />
        ) : null}
    </main>
  );
}
