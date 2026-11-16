import React, { useState, useEffect } from "react";
import "./App.css";

import ExpensePage from "./pages/ExpensePage.jsx";
import CategoryPage from "./pages/CategoryPage.jsx";
import PaymentMethodPage from "./pages/PaymentMethodPage.jsx";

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

export default function App() {
  const [expenses, setExpenses] = useState([]);
  const [categories, setCategories] = useState([]);
  const [paymentMethods, setPaymentMethods] = useState([]);
  const [error, setError] = useState("");

  // Load initial data
  useEffect(() => {
    loadExpenses();
    loadCategories();
    loadPaymentMethods();
  }, []);

  const loadExpenses = async () => {
    try {
      const data = await listExpenses();
      setExpenses(data);
      setError("");
    } catch (e) {
      setError("Failed to load expenses");
    }
  };

  const loadCategories = async () => {
    try {
      const data = await listCategories();
      setCategories(data);
      setError("");
    } catch (e) {
      setError("Failed to load categories");
    }
  };

  const loadPaymentMethods = async () => {
    try {
      const data = await listPaymentMethods();
      setPaymentMethods(data);
      setError("");
    } catch (e) {
      setError("Failed to load payment methods");
    }
  };

  // Expense handlers
  const handleCreateExpense = async (item) => {
    try {
      const newItem = await createExpense(item);
      setExpenses((prev) => [...prev, newItem]);
      setError("");
    } catch (e) {
      setError("Failed to create expense");
    }
  };

  const handleUpdateExpense = async (id, updates) => {
    try {
      const updated = await updateExpense(id, updates);
      setExpenses((prev) =>
        prev.map((item) => (item.id === id ? updated : item))
      );
      setError("");
    } catch (e) {
      setError("Failed to update expense");
    }
  };

  const handleDeleteExpense = async (id) => {
    try {
      await deleteExpense(id);
      setExpenses((prev) => prev.filter((item) => item.id !== id));
      setError("");
    } catch (e) {
      setError("Failed to delete expense");
    }
  };

  // Category handlers
  const handleCreateCategory = async (item) => {
    try {
      const newItem = await createCategory(item);
      setCategories((prev) => [...prev, newItem]);
      setError("");
    } catch (e) {
      setError("Failed to create category");
    }
  };

  const handleUpdateCategory = async (id, updates) => {
    try {
      const updated = await updateCategory(id, updates);
      setCategories((prev) =>
        prev.map((item) => (item.id === id ? updated : item))
      );
      setError("");
    } catch (e) {
      setError("Failed to update category");
    }
  };

  const handleDeleteCategory = async (id) => {
    try {
      await deleteCategory(id);
      setCategories((prev) => prev.filter((item) => item.id !== id));
      setError("");
    } catch (e) {
      setError("Failed to delete category");
    }
  };

  // PaymentMethod handlers
  const handleCreatePaymentMethod = async (item) => {
    try {
      const newItem = await createPaymentMethod(item);
      setPaymentMethods((prev) => [...prev, newItem]);
      setError("");
    } catch (e) {
      setError("Failed to create payment method");
    }
  };

  const handleUpdatePaymentMethod = async (id, updates) => {
    try {
      const updated = await updatePaymentMethod(id, updates);
      setPaymentMethods((prev) =>
        prev.map((item) => (item.id === id ? updated : item))
      );
      setError("");
    } catch (e) {
      setError("Failed to update payment method");
    }
  };

  const handleDeletePaymentMethod = async (id) => {
    try {
      await deletePaymentMethod(id);
      setPaymentMethods((prev) => prev.filter((item) => item.id !== id));
      setError("");
    } catch (e) {
      setError("Failed to delete payment method");
    }
  };

  return (
    <div className="App">
      <h1>Expense Tracker</h1>
      {error && (
        <div role="alert" className="error-alert">
          {error}
        </div>
      )}
      <ExpensePage
        items={expenses}
        onCreate={handleCreateExpense}
        onUpdate={handleUpdateExpense}
        onDelete={handleDeleteExpense}
        onToggle={() => {}}
      />
      <CategoryPage
        items={categories}
        onCreate={handleCreateCategory}
        onUpdate={handleUpdateCategory}
        onDelete={handleDeleteCategory}
        onToggle={() => {}}
      />
      <PaymentMethodPage
        items={paymentMethods}
        onCreate={handleCreatePaymentMethod}
        onUpdate={handleUpdatePaymentMethod}
        onDelete={handleDeletePaymentMethod}
        onToggle={() => {}}
      />
    </div>
  );
}