import React, { useState, useEffect } from "react";
import "./App.css";
import NotePage from "./pages/NotePage.jsx";
import TagPage from "./pages/TagPage.jsx";
import {
  listNotes,
  createNote,
  updateNote,
  deleteNote,
  listTags,
  createTag,
  updateTag,
  deleteTag,
} from "./api.js";

export default function App() {
  const [notes, setNotes] = useState([]);
  const [tags, setTags] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    async function fetchNotes() {
      try {
        const data = await listNotes();
        setNotes(data);
      } catch (e) {
        setError(e.message || "Failed to fetch notes");
      }
    }

    async function fetchTags() {
      try {
        const data = await listTags();
        setTags(data);
      } catch (e) {
        setError(e.message || "Failed to fetch tags");
      }
    }

    fetchNotes();
    fetchTags();
  }, []);

  const handleCreateNote = async (note) => {
    try {
      const newNote = await createNote(note);
      setNotes((prev) => [...prev, newNote]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create note");
    }
  };

  const handleUpdateNote = async (note, updates) => {
    try {
      const updated = await updateNote(note, updates);
      setNotes((prev) =>
        prev.map((n) => (n.id === updated.id ? updated : n))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update note");
    }
  };

  const handleDeleteNote = async (note) => {
    try {
      await deleteNote(note);
      setNotes((prev) => prev.filter((n) => n.id !== note.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete note");
    }
  };

  const handleToggleNote = async (note) => {
    try {
      const toggled = await updateNote(note, { pinned: !note.pinned });
      setNotes((prev) =>
        prev.map((n) => (n.id === toggled.id ? toggled : n))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to toggle note");
    }
  };

  const handleCreateTag = async (tag) => {
    try {
      const newTag = await createTag(tag);
      setTags((prev) => [...prev, newTag]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create tag");
    }
  };

  const handleUpdateTag = async (tag, updates) => {
    try {
      const updated = await updateTag(tag, updates);
      setTags((prev) =>
        prev.map((t) => (t.id === updated.id ? updated : t))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update tag");
    }
  };

  const handleDeleteTag = async (tag) => {
    try {
      await deleteTag(tag);
      setTags((prev) => prev.filter((t) => t.id !== tag.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete tag");
    }
  };

  return (
    <div className="app">
      <h1>Notes Management App</h1>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <NotePage
        items={notes}
        onCreate={handleCreateNote}
        onUpdate={handleUpdateNote}
        onDelete={handleDeleteNote}
        onToggle={handleToggleNote}
      />
      <TagPage
        items={tags}
        onCreate={handleCreateTag}
        onUpdate={handleUpdateTag}
        onDelete={handleDeleteTag}
        onToggle={() => {}}
      />
    </div>
  );
}