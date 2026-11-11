import { useState } from "react";

export default function LessonForm({ onCreate }) {
  const [course, setCourse] = useState("");
  const [title, setTitle] = useState("");
  const [position, setPosition] = useState(1);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        course: course === "" ? null : Number(course),
        title: title,
        position: position,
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
      setPosition(1);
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
          <span>Course (Course id)</span>
          <input type="number" value={course} placeholder="ID of an existing course" onChange={(event) => setCourse(event.target.value)} />
        </label>
        <label className="field">
          <span>Title</span>
          <input type="text" value={title} onChange={(event) => setTitle(value)} />
        </label>
        <label className="field">
          <span>Position</span>
          <input type="number" value={position} onChange={(event) => setPosition(Number(value))} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
