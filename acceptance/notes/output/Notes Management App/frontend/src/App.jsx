import React, { useState, useEffect } from "react";
import "./App.css";
import NoteForm from "./components/NoteForm.jsx";
import NoteList from "./components/NoteList.jsx";
import { listNotes, createNote, updateNote, deleteNote } from "./api.js";

export default function App() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  // Load notes on mount
  useEffect(() => {
    async function fetchNotes() {
      try {
        const data = await listNotes();
        setItems(data);
      } catch (err) {
        setError(err.message || "Failed to load notes.");
      }
    }
    fetchNotes();
  }, []);

  const handleCreate = async (note) => {
    try {
      const newNote = await createNote(note);
      setItems((prev) => [...prev, newNote]);
      setError("");
    } catch (err) {
      setError(err.message || "Failed to create note.");
    }
  };

  const handleToggle = async (item) => {
    try {
      const updated = await updateNote(item.id, {
        completed: !item.completed,
      });
      setItems((prev) =>
        prev.map((n) => (n.id === updated.id ? updated : n))
      );
      setError("");
    } catch (err) {
      setError(err.message || "Failed to toggle note.");
    }
  };

  const handleUpdate = async (item, changes) => {
    try {
      const updated = await updateNote(item.id, changes);
      setItems((prev) =>
        prev.map((n) => (n.id === updated.id ? updated : n))
      );
      setError("");
    } catch (err) {
      setError(err.message || "Failed to update note.");
    }
  };

  const handleDelete = async (item) => {
    try {
      await deleteNote(item.id);
      setItems((prev) => prev.filter((n) => n.id !== item.id));
      setError("");
    } catch (err) {
      setError(err.message || "Failed to delete note.");
    }
  };

  return (
    <div className="app">
      <h1>Notes</h1>
      {error && (
        <p role="alert" className="alert">
          {error}
        </p>
      )}
      <NoteForm onCreate={handleCreate} />
      <NoteList
        items={items}
        onToggle={handleToggle}
        onUpdate={handleUpdate}
        onDelete={handleDelete}
      />
    </div>
  );
}