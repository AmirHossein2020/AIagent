import { useState } from "react";

export default function TaskForm({ onCreate }) {
  const [project, setProject] = useState("");
  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState('low');
  const [due_date, setDue_date] = useState("");
  const [status, setStatus] = useState('todo');
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
      if (!String(title).trim()) {
        setError("A title is required.");
        return;
      }
    const payload = {
        project: project === "" ? null : Number(project),
        title: title,
        priority: priority,
        due_date: due_date,
        status: status,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setTitle("");
      setPriority('low');
      setDue_date("");
      setStatus('todo');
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
          <span>Project (Project id)</span>
          <input type="number" value={project} placeholder="ID of an existing project" onChange={(event) => setProject(event.target.value)} />
        </label>
        <label className="field">
          <span>Title</span>
          <input type="text" value={title} onChange={(event) => setTitle(event.target.value)} />
        </label>
        <label className="field">
          <span>Priority</span>
          <select value={priority} onChange={(event) => setPriority(event.target.value)}>
            <option key="low" value="low">low</option>
            <option key="medium" value="medium">medium</option>
            <option key="high" value="high">high</option>
          </select>
        </label>
        <label className="field">
          <span>Due date</span>
          <input type="date" value={due_date} onChange={(event) => setDue_date(event.target.value)} />
        </label>
        <label className="field">
          <span>Status</span>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option key="todo" value="todo">todo</option>
            <option key="in_progress" value="in_progress">in_progress</option>
            <option key="done" value="done">done</option>
          </select>
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
