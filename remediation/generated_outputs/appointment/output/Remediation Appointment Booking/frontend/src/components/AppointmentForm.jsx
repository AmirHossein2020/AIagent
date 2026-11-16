import { useState } from "react";

export default function AppointmentForm({ onCreate }) {
  const [customer, setCustomer] = useState("");
  const [service, setService] = useState("");
  const [staff_member, setStaff_member] = useState("");
  const [starts_at, setStarts_at] = useState("");
  const [ends_at, setEnds_at] = useState("");
  const [status, setStatus] = useState('scheduled');
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
      if (!String(starts_at).trim()) {
        setError("A starts at is required.");
        return;
      }
      if (!String(ends_at).trim()) {
        setError("A ends at is required.");
        return;
      }
    const payload = {
        customer: customer === "" ? null : Number(customer),
        service: service === "" ? null : Number(service),
        staff_member: staff_member === "" ? null : Number(staff_member),
        starts_at: starts_at,
        ends_at: ends_at,
        status: status,
        notes: notes,
    };
    // Validation returns early, so `saving` is only raised once the payload is
    // actually submitted; otherwise the Add button disabled itself forever.
    setSaving(true);
    try {
      await onCreate(payload);
      setStarts_at("");
      setEnds_at("");
      setStatus('scheduled');
      setNotes("");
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
          <span>Customer (Customer id)</span>
          <input type="number" value={customer} placeholder="ID of an existing customer" onChange={(event) => setCustomer(event.target.value)} />
        </label>
        <label className="field">
          <span>Service (Service id)</span>
          <input type="number" value={service} placeholder="ID of an existing service" onChange={(event) => setService(event.target.value)} />
        </label>
        <label className="field">
          <span>Staff member (StaffMember id)</span>
          <input type="number" value={staff_member} placeholder="ID of an existing staff_member" onChange={(event) => setStaff_member(event.target.value)} />
        </label>
        <label className="field">
          <span>Starts at</span>
          <input type="datetime-local" value={starts_at} onChange={(event) => setStarts_at(event.target.value)} />
        </label>
        <label className="field">
          <span>Ends at</span>
          <input type="datetime-local" value={ends_at} onChange={(event) => setEnds_at(event.target.value)} />
        </label>
        <label className="field">
          <span>Status</span>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option key="scheduled" value="scheduled">scheduled</option>
            <option key="completed" value="completed">completed</option>
            <option key="cancelled" value="cancelled">cancelled</option>
          </select>
        </label>
        <label className="field">
          <span>Notes</span>
          <textarea value={notes} onChange={(event) => setNotes(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
