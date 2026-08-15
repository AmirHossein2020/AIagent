import TodoItem from "./TodoItem.jsx";

export default function TodoList({ todos, onDelete }) {
  if (!todos.length) return <p>No todos yet.</p>;
  return <ul>{todos.map((todo) => <TodoItem key={todo.id} todo={todo} onDelete={onDelete} />)}</ul>;
}
