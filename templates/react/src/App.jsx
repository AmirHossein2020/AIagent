import { useState } from "react";
import TodoForm from "./components/TodoForm.jsx";
import TodoList from "./components/TodoList.jsx";

export default function App() {
  const [todos, setTodos] = useState([]);
  const addTodo = (todo) => setTodos((items) => [...items, { id: crypto.randomUUID(), ...todo }]);
  const removeTodo = (id) => setTodos((items) => items.filter((todo) => todo.id !== id));
  return <main><h1>Todo App</h1><TodoForm onAdd={addTodo} /><TodoList todos={todos} onDelete={removeTodo} /></main>;
}
