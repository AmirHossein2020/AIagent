import { useState } from "react";

export default function NoteForm({ onCreate }) {
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [pinned, setPinned] = useState(false);
  const [tags, setTags] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        title: title,
        body: body,
        pinned: pinned,
        tags: tags.split(",").map((entry) => Number(entry.trim())).filter((entry) => !Number.isNaN(entry)),
    };
    setSaving(true);
    setError("");
      if (!String(title).trim()) {
        setError("A title is required.");
        return;
      }
      if (!String(body).trim()) {
        setError("A body is required.");
        return;
      }
      if (!String(pinned).trim()) {
        setError("A pinned is required.");
        return;
      }
    try {
      await onCreate(payload);
      setTitle("");
      setBody("");
      setPinned(false);
    } catch (submitError) {
      setError(submitError.message || "Could not save the record.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="item-form" onSubmit={handleSubmit}>
      <div className="item-form__fields">
        <label className="field">
          <span>Title</span>
          <input type="text" value={title} onChange={(event) => setTitle(value)} />
        </label>
        <label className="field">
          <span>Body</span>
          <textarea value={body} onChange={(event) => setBody(event.target.value)} />
        </label>
        <label className="field field--inline">
          <span>Pinned</span>
          <input type="checkbox" checked={pinned} onChange={(event) => setPinned(event.target.checked)} />
        </label>
        <label className="field">
          <span>Tags (Tag ids, comma separated)</span>
          <input type="text" value={tags} onChange={(event) => setTags(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
