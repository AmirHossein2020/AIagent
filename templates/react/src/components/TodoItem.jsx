export default function TodoItem({ todo, onDelete }) {
  return <li>{todo.title}{todo.description ? ` — ${todo.description}` : ""} <button type="button" onClick={() => onDelete(todo.id)}>Delete</button></li>;
}
