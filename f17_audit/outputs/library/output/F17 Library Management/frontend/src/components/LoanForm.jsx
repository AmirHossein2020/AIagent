import { useState } from "react";

export default function LoanForm({ onCreate }) {
  const [book, setBook] = useState("");
  const [member, setMember] = useState("");
  const [borrowed_at, setBorrowed_at] = useState("");
  const [due_at, setDue_at] = useState("");
  const [returned_at, setReturned_at] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
      if (!String(borrowed_at).trim()) {
        setError("A borrowed at is required.");
        return;
      }
      if (!String(due_at).trim()) {
        setError("A due at is required.");
        return;
      }
    const payload = {
        book: book === "" ? null : Number(book),
        member: member === "" ? null : Number(member),
        borrowed_at: borrowed_at,
        due_at: due_at,
        returned_at: returned_at,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setBorrowed_at("");
      setDue_at("");
      setReturned_at("");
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
          <span>Borrowed at</span>
          <input type="datetime-local" value={borrowed_at} onChange={(event) => setBorrowed_at(event.target.value)} />
        </label>
        <label className="field">
          <span>Due at</span>
          <input type="datetime-local" value={due_at} onChange={(event) => setDue_at(event.target.value)} />
        </label>
        <label className="field">
          <span>Returned at</span>
          <input type="datetime-local" value={returned_at} onChange={(event) => setReturned_at(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
