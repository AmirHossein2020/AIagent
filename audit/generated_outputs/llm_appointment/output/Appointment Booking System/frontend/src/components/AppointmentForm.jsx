import { useState } from "react";

export default function AppointmentForm({ onCreate }) {
  const [start_time, setStart_time] = useState("");
  const [end_time, setEnd_time] = useState("");
  const [status, setStatus] = useState('pending');
  const [service, setService] = useState("");
  const [staff_member, setStaff_member] = useState("");
  const [customer, setCustomer] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const payload = {
        start_time: start_time,
        end_time: end_time,
        status: status,
        service: service === "" ? null : Number(service),
        staff_member: staff_member === "" ? null : Number(staff_member),
        customer: customer === "" ? null : Number(customer),
    };
    setSaving(true);
    setError("");
      if (!String(start_time).trim()) {
        setError("A start time is required.");
        return;
      }
      if (!String(end_time).trim()) {
        setError("A end time is required.");
        return;
      }
      if (!String(status).trim()) {
        setError("A status is required.");
        return;
      }
    try {
      await onCreate(payload);
      setStart_time("");
      setEnd_time("");
      setStatus('pending');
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
          <span>Start time</span>
          <input type="datetime-local" value={start_time} onChange={(event) => setStart_time(value)} />
        </label>
        <label className="field">
          <span>End time</span>
          <input type="datetime-local" value={end_time} onChange={(event) => setEnd_time(value)} />
        </label>
        <label className="field">
          <span>Status</span>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option key="pending" value="pending">pending</option>
            <option key="confirmed" value="confirmed">confirmed</option>
            <option key="cancelled" value="cancelled">cancelled</option>
          </select>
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
          <span>Customer (Customer id)</span>
          <input type="number" value={customer} placeholder="ID of an existing customer" onChange={(event) => setCustomer(event.target.value)} />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
