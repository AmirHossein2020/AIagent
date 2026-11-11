import { useState, useEffect } from "react";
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
        const list = await listShoppings();
        setItems(list);
        setError("");
      } catch (e) {
        setError(e.message || "Failed to load items.");
      }
    }
    fetchItems();
  }, []);

  const handleCreate = async (data) => {
    try {
      const newItem = await createShopping(data);
      setItems((prev) => [...prev, newItem]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create item.");
    }
  };

  const handleToggle = async (item) => {
    try {
      const updated = await updateShopping(item.id, {
        completed: !item.completed,
      });
      setItems((prev) =>
        prev.map((i) => (i.id === item.id ? updated : i))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to toggle item.");
    }
  };

  const handleUpdate = async (item, data) => {
    try {
      const updated = await updateShopping(item.id, data);
      setItems((prev) =>
        prev.map((i) => (i.id === item.id ? updated : i))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update item.");
    }
  };

  const handleDelete = async (item) => {
    try {
      await deleteShopping(item.id);
      setItems((prev) => prev.filter((i) => i.id !== item.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete item.");
    }
  };

  return (
    <div className="app">
      <h1>Shopping List</h1>
      {error && (
        <p role="alert" className="form-error">
          {error}
        </p>
      )}
      <ShoppingForm onCreate={handleCreate} />
      <ShoppingList
        items={items}
        onToggle={handleToggle}
        onUpdate={handleUpdate}
        onDelete={handleDelete}
      />
    </div>
  );
}