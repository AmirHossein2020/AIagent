import { useEffect, useState } from "react";
import "./App.css";
import ShoppingForm from "./components/ShoppingForm.jsx";
import ShoppingList from "./components/ShoppingList.jsx";
import {
  listShoppings,
  createShopping,
  updateShopping,
  deleteShopping,
} from "./api.js";

export default function App() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    async function fetchItems() {
      try {
        const data = await listShoppings();
        setItems(data);
      } catch (e) {
        setError(e.message || "Failed to load items.");
      }
    }
    fetchItems();
  }, []);

  async function handleCreate(title, description) {
    try {
      const newItem = await createShopping({ title, description });
      setItems((prev) => [...prev, newItem]);
    } catch (e) {
      setError(e.message || "Failed to create item.");
    }
  }

  async function handleToggle(item) {
    try {
      const updated = await updateShopping(item.id, {
        completed: !item.completed,
      });
      setItems((prev) =>
        prev.map((i) => (i.id === item.id ? updated : i))
      );
    } catch (e) {
      setError(e.message || "Failed to update item.");
    }
  }

  async function handleUpdate(item, updates) {
    try {
      const updated = await updateShopping(item.id, updates);
      setItems((prev) =>
        prev.map((i) => (i.id === item.id ? updated : i))
      );
    } catch (e) {
      setError(e.message || "Failed to update item.");
    }
  }

  async function handleDelete(item) {
    try {
      await deleteShopping(item.id);
      setItems((prev) => prev.filter((i) => i.id !== item.id));
    } catch (e) {
      setError(e.message || "Failed to delete item.");
    }
  }

  return (
    <div className="app">
      <h1>Shopping List</h1>
      <ShoppingForm onCreate={handleCreate} />
      <ShoppingList
        items={items}
        onToggle={handleToggle}
        onUpdate={handleUpdate}
        onDelete={handleDelete}
      />
      {error && (
        <p role="alert" className="error-message">
          {error}
        </p>
      )}
    </div>
  );
}