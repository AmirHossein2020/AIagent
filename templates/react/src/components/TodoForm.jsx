import { useState } from "react";

export default function TodoForm({ onAdd }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");

  function submit(event) {
    event.preventDefault();
    if (!title.trim()) return;
    onAdd({ title: title.trim(), description: description.trim() });
    setTitle("");
    setDescription("");
  }

  return <form onSubmit={submit}><input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Title" /><input value={description} onChange={(event) => setDescription(event.target.value)} placeholder="Description" /><button type="submit">Add</button></form>;
}
