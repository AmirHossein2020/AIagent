import React, { useEffect, useState } from "react";
import "./App.css";
import TodoForm from "./components/TodoForm.jsx";
import TodoList from "./components/TodoList.jsx";
import { listTodos, createTodo, updateTodo, deleteTodo } from "./api.js";

export default function App() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  // Load todos on mount
  useEffect(() => {
    async function fetchTodos() {
      try {
        const data = await listTodos();
        setItems(data);
      } catch (e) {
        setError(e.message || "Failed to load todos.");
      }
    }
    fetchTodos();
  }, []);

  const handleCreate = async (todo) => {
    try {
      const newTodo = await createTodo(todo);
      setItems((prev) => [...prev, newTodo]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create todo.");
    }
  };

  const handleToggle = async (item) => {
    try {
      const updated = await updateTodo(item.id, {
        completed: !item.completed,
      });
      setItems((prev) =>
        prev.map((t) => (t.id === item.id ? updated : t))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update todo.");
    }
  };

  const handleUpdate = async (item, data) => {
    try {
      const updated = await updateTodo(item.id, data);
      setItems((prev) =>
        prev.map((t) => (t.id === item.id ? updated : t))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update todo.");
    }
  };

  const handleDelete = async (item) => {
    try {
      await deleteTodo(item.id);
      setItems((prev) => prev.filter((t) => t.id !== item.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete todo.");
    }
  };

  return (
    <div className="app">
      <h1>Todo List</h1>
      <TodoForm onCreate={handleCreate} />
      {error && (
        <p role="alert" className="form-error">
          {error}
        </p>
      )}
      <TodoList
        items={items}
        onToggle={handleToggle}
        onUpdate={handleUpdate}
        onDelete={handleDelete}
      />
    </div>
  );
}