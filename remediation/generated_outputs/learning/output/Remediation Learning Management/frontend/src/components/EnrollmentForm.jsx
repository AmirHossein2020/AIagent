import { useState } from "react";

export default function EnrollmentForm({ onCreate }) {
  const [course, setCourse] = useState("");
  const [student, setStudent] = useState("");
  const [status, setStatus] = useState('active');
  const [enrolled_at, setEnrolled_at] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    const payload = {
        course: course === "" ? null : Number(course),
        student: student === "" ? null : Number(student),
        status: status,
        enrolled_at: enrolled_at,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setStatus('active');
      setEnrolled_at("");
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
          <span>Student (Student id)</span>
          <input type="number" value={student} placeholder="ID of an existing student" onChange={(event) => setStudent(event.target.value)} />
        </label>
        <label className="field">
          <span>Status</span>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option key="active" value="active">active</option>
            <option key="completed" value="completed">completed</option>
            <option key="dropped" value="dropped">dropped</option>
          </select>
        </label>
        <label className="field">
          <span>Enrolled at</span>
          <input type="datetime-local" value={enrolled_at} onChange={(event) => setEnrolled_at(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
