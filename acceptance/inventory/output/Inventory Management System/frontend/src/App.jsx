import { useEffect, useState } from "react";
import "./App.css";
import InventoryForm from "./components/InventoryForm.jsx";
import InventoryList from "./components/InventoryList.jsx";
import {
  listInventories,
  createInventory,
  updateInventory,
  deleteInventory,
} from "./api.js";

export default function App() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  // Load initial inventory list
  useEffect(() => {
    async function fetchInventories() {
      try {
        const data = await listInventories();
        setItems(data);
      } catch (err) {
        setError(err.message || "Failed to load inventories.");
      }
    }
    fetchInventories();
  }, []);

  // Create a new inventory item
  async function handleCreate({ title, description }) {
    try {
      const newItem = await createInventory({ title, description });
      setItems((prev) => [...prev, newItem]);
    } catch (err) {
      setError(err.message || "Failed to create inventory.");
    }
  }

  // Toggle completed status
  async function handleToggle(item) {
    try {
      const updated = await updateInventory(item.id, {
        completed: !item.completed,
      });
      setItems((prev) =>
        prev.map((i) => (i.id === updated.id ? updated : i))
      );
    } catch (err) {
      setError(err.message || "Failed to toggle inventory.");
    }
  }

  // Update title/description
  async function handleUpdate(item, updates) {
    try {
      const updated = await updateInventory(item.id, updates);
      setItems((prev) =>
        prev.map((i) => (i.id === updated.id ? updated : i))
      );
    } catch (err) {
      setError(err.message || "Failed to update inventory.");
    }
  }

  // Delete an inventory item
  async function handleDelete(item) {
    try {
      await deleteInventory(item.id);
      setItems((prev) => prev.filter((i) => i.id !== item.id));
    } catch (err) {
      setError(err.message || "Failed to delete inventory.");
    }
  }

  return (
    <main className="app">
      <h1>Inventory Management</h1>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <InventoryForm onCreate={handleCreate} />
      <InventoryList
        items={items}
        onToggle={handleToggle}
        onUpdate={handleUpdate}
        onDelete={handleDelete}
      />
    </main>
  );
}