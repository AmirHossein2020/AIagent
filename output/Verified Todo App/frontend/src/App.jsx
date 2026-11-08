import { useEffect, useState } from "react";

import TodoForm from "./components/TodoForm.jsx";
import TodoList from "./components/TodoList.jsx";
import { createTodo, deleteTodo, listTodos, updateTodo } from "./api.js";
import "./App.css";

export default function App() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    listTodos()
      .then((data) => {
        if (active) {
          setItems(Array.isArray(data) ? data : data.results ?? []);
          setError("");
        }
      })
      .catch((loadError) => {
        if (active) {
          setError(loadError.message || "Could not load items from the API.");
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleCreate(payload) {
    const created = await createTodo(payload);
    setItems((current) => [created, ...current]);
  }

  async function handleUpdate(item, payload) {
    const updated = await updateTodo(item.id, payload);
    setItems((current) => current.map((entry) => (entry.id === updated.id ? updated : entry)));
  }

  async function handleToggle(item) {
    await handleUpdate(item, { completed: !item.completed });
  }

  async function handleDelete(item) {
    await deleteTodo(item.id);
    setItems((current) => current.filter((entry) => entry.id !== item.id));
  }

  return (
    <main className="app">
      <header className="app__header">
        <h1>Todos</h1>
        <p className="app__subtitle">
          {loading ? "Loading..." : `${items.filter((item) => !item.completed).length} open / ${items.length} total`}
        </p>
      </header>
      <TodoForm onCreate={handleCreate} />
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
      <TodoList items={items} onToggle={handleToggle} onUpdate={handleUpdate} onDelete={handleDelete} />
    </main>
  );
}
