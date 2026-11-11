import { useState, useEffect } from "react";
import "./App.css";

import SpendEntryPage from "./pages/SpendEntryPage.jsx";
import SpendTypePage from "./pages/SpendTypePage.jsx";
import PaymentMethodPage from "./pages/PaymentMethodPage.jsx";

import {
  listSpendEntries,
  createSpendEntry,
  updateSpendEntry,
  deleteSpendEntry,
  listSpendTypes,
  createSpendType,
  updateSpendType,
  deleteSpendType,
  listPaymentMethods,
  createPaymentMethod,
  updatePaymentMethod,
  deletePaymentMethod,
} from "./api.js";

export default function App() {
  const [spendEntries, setSpendEntries] = useState([]);
  const [spendTypes, setSpendTypes] = useState([]);
  const [paymentMethods, setPaymentMethods] = useState([]);
  const [error, setError] = useState("");

  // Fetch all resources on mount
  useEffect(() => {
    fetchSpendEntries();
    fetchSpendTypes();
    fetchPaymentMethods();
  }, []);

  // Fetch functions
  async function fetchSpendEntries() {
    try {
      const data = await listSpendEntries();
      setSpendEntries(data);
    } catch (e) {
      setError(e.message || "Failed to load spend entries");
    }
  }

  async function fetchSpendTypes() {
    try {
      const data = await listSpendTypes();
      setSpendTypes(data);
    } catch (e) {
      setError(e.message || "Failed to load spend types");
    }
  }

  async function fetchPaymentMethods() {
    try {
      const data = await listPaymentMethods();
      setPaymentMethods(data);
    } catch (e) {
      setError(e.message || "Failed to load payment methods");
    }
  }

  // CRUD handlers for SpendEntry
  async function handleCreateSpendEntry(item) {
    try {
      await createSpendEntry(item);
      await fetchSpendEntries();
    } catch (e) {
      setError(e.message || "Failed to create spend entry");
    }
  }

  async function handleUpdateSpendEntry(oldItem, newItem) {
    try {
      await updateSpendEntry(oldItem, newItem);
      await fetchSpendEntries();
    } catch (e) {
      setError(e.message || "Failed to update spend entry");
    }
  }

  async function handleDeleteSpendEntry(item) {
    try {
      await deleteSpendEntry(item);
      await fetchSpendEntries();
    } catch (e) {
      setError(e.message || "Failed to delete spend entry");
    }
  }

  // CRUD handlers for SpendType
  async function handleCreateSpendType(item) {
    try {
      await createSpendType(item);
      await fetchSpendTypes();
    } catch (e) {
      setError(e.message || "Failed to create spend type");
    }
  }

  async function handleUpdateSpendType(oldItem, newItem) {
    try {
      await updateSpendType(oldItem, newItem);
      await fetchSpendTypes();
    } catch (e) {
      setError(e.message || "Failed to update spend type");
    }
  }

  async function handleDeleteSpendType(item) {
    try {
      await deleteSpendType(item);
      await fetchSpendTypes();
    } catch (e) {
      setError(e.message || "Failed to delete spend type");
    }
  }

  // CRUD handlers for PaymentMethod
  async function handleCreatePaymentMethod(item) {
    try {
      await createPaymentMethod(item);
      await fetchPaymentMethods();
    } catch (e) {
      setError(e.message || "Failed to create payment method");
    }
  }

  async function handleUpdatePaymentMethod(oldItem, newItem) {
    try {
      await updatePaymentMethod(oldItem, newItem);
      await fetchPaymentMethods();
    } catch (e) {
      setError(e.message || "Failed to update payment method");
    }
  }

  async function handleDeletePaymentMethod(item) {
    try {
      await deletePaymentMethod(item);
      await fetchPaymentMethods();
    } catch (e) {
      setError(e.message || "Failed to delete payment method");
    }
  }

  // Dummy toggle handler (not used by current components)
  function handleToggle() {}

  return (
    <main className="app">
      <h1>Spending Logger</h1>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <SpendEntryPage
        items={spendEntries}
        onCreate={handleCreateSpendEntry}
        onUpdate={handleUpdateSpendEntry}
        onDelete={handleDeleteSpendEntry}
        onToggle={handleToggle}
      />
      <SpendTypePage
        items={spendTypes}
        onCreate={handleCreateSpendType}
        onUpdate={handleUpdateSpendType}
        onDelete={handleDeleteSpendType}
        onToggle={handleToggle}
      />
      <PaymentMethodPage
        items={paymentMethods}
        onCreate={handleCreatePaymentMethod}
        onUpdate={handleUpdatePaymentMethod}
        onDelete={handleDeletePaymentMethod}
        onToggle={handleToggle}
      />
    </main>
  );
}