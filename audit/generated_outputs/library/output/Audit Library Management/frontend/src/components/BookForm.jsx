import { useState } from "react";

export default function BookForm({ onCreate }) {
  const [title, setTitle] = useState("");
  const [isbn, setIsbn] = useState("");
  const [published_year, setPublished_year] = useState(0);
  const [authors, setAuthors] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        title: title,
        isbn: isbn,
        published_year: published_year,
        authors: authors.split(",").map((entry) => Number(entry.trim())).filter((entry) => !Number.isNaN(entry)),
    };
    setSaving(true);
    setError("");
      if (!String(title).trim()) {
        setError("A title is required.");
        return;
      }
    try {
      await onCreate(payload);
      setTitle("");
      setIsbn("");
      setPublished_year(0);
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
          <span>Isbn</span>
          <input type="text" value={isbn} onChange={(event) => setIsbn(value)} />
        </label>
        <label className="field">
          <span>Published year</span>
          <input type="number" value={published_year} onChange={(event) => setPublished_year(Number(value))} />
        </label>
        <label className="field">
          <span>Authors (Author ids, comma separated)</span>
          <input type="text" value={authors} onChange={(event) => setAuthors(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
