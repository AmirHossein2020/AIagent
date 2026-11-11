import { useState } from "react";

export default function LoanForm({ onCreate }) {
  const [book, setBook] = useState("");
  const [member, setMember] = useState("");
  const [due_date, setDue_date] = useState("");
  const [returned_date, setReturned_date] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        book: book === "" ? null : Number(book),
        member: member === "" ? null : Number(member),
        due_date: due_date,
        returned_date: returned_date,
    };
    setSaving(true);
    setError("");
      if (!String(due_date).trim()) {
        setError("A due date is required.");
        return;
      }
    try {
      await onCreate(payload);
      setDue_date("");
      setReturned_date("");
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
          <span>Book (Book id)</span>
          <input type="number" value={book} placeholder="ID of an existing book" onChange={(event) => setBook(event.target.value)} />
        </label>
        <label className="field">
          <span>Member (Member id)</span>
          <input type="number" value={member} placeholder="ID of an existing member" onChange={(event) => setMember(event.target.value)} />
        </label>
        <label className="field">
          <span>Due date</span>
          <input type="date" value={due_date} onChange={(event) => setDue_date(value)} />
        </label>
        <label className="field">
          <span>Returned date</span>
          <input type="date" value={returned_date} onChange={(event) => setReturned_date(value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
