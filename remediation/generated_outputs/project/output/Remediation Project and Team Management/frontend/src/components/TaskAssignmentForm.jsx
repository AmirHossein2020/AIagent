import { useState } from "react";

export default function TaskAssignmentForm({ onCreate }) {
  const [task, setTask] = useState("");
  const [team_member, setTeam_member] = useState("");
  const [assigned_at, setAssigned_at] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    const payload = {
        task: task === "" ? null : Number(task),
        team_member: team_member === "" ? null : Number(team_member),
        assigned_at: assigned_at,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setAssigned_at("");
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
          <span>Task (Task id)</span>
          <input type="number" value={task} placeholder="ID of an existing task" onChange={(event) => setTask(event.target.value)} />
        </label>
        <label className="field">
          <span>Team member (TeamMember id)</span>
          <input type="number" value={team_member} placeholder="ID of an existing team_member" onChange={(event) => setTeam_member(event.target.value)} />
        </label>
        <label className="field">
          <span>Assigned at</span>
          <input type="datetime-local" value={assigned_at} onChange={(event) => setAssigned_at(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
