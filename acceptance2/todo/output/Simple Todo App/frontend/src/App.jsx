import { useState, useEffect } from "react";
import TaskPage from "./pages/TaskPage.jsx";
import { listTasks, createTask, updateTask, deleteTask } from "./api.js";
import "./App.css";

export default function App() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    async function fetchTasks() {
      try {
        const data = await listTasks();
        setItems(data);
      } catch (e) {
        setError(e.message || "Failed to load tasks");
      }
    }
    fetchTasks();
  }, []);

  const handleCreate = async (newItem) => {
    try {
      const created = await createTask(newItem);
      setItems((prev) => [...prev, created]);
    } catch (e) {
      setError(e.message || "Failed to create task");
    }
  };

  const handleUpdate = async (updatedItem) => {
    try {
      const updated = await updateTask(updatedItem);
      setItems((prev) =>
        prev.map((i) => (i.id === updated.id ? updated : i))
      );
    } catch (e) {
      setError(e.message || "Failed to update task");
    }
  };

  const handleDelete = async (item) => {
    try {
      await deleteTask(item.id);
      setItems((prev) => prev.filter((i) => i.id !== item.id));
    } catch (e) {
      setError(e.message || "Failed to delete task");
    }
  };

  const handleToggle = async (item) => {
    try {
      const toggled = { ...item, completed: !item.completed };
      const updated = await updateTask(toggled);
      setItems((prev) =>
        prev.map((i) => (i.id === updated.id ? updated : i))
      );
    } catch (e) {
      setError(e.message || "Failed to toggle task");
    }
  };

  return (
    <div className="app">
      <h1>Simple Todo App</h1>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <TaskPage
        items={items}
        onCreate={handleCreate}
        onUpdate={handleUpdate}
        onDelete={handleDelete}
        onToggle={handleToggle}
      />
    </div>
  );
}