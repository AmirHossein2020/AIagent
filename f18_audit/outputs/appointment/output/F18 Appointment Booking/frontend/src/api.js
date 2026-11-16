const API_BASE = (import.meta.env.VITE_API_BASE ?? "/api").replace(/\/$/, "");

function formatError(data) {
  if (!data || typeof data !== "object") {
    return "";
  }
  if (typeof data.detail === "string") {
    return data.detail;
  }
  return Object.entries(data)
    .map(([field, messages]) => `${field}: ${Array.isArray(messages) ? messages.join(" ") : messages}`)
    .join("\n");
}

// Field-scoped messages, so a rejected value can be shown under its own input
// instead of only in one global alert.
function fieldErrors(data) {
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    return {};
  }
  const errors = {};
  for (const [field, messages] of Object.entries(data)) {
    if (field === "detail" || field === "non_field_errors") {
      continue;
    }
    const text = Array.isArray(messages) ? messages.join(" ") : String(messages);
    if (text) {
      errors[field] = text;
    }
  }
  return errors;
}

async function request(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (response.status === 204) {
    return null;
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = formatError(data);
    const error = new Error(detail || `Request failed with status ${response.status}`);
    error.status = response.status;
    error.fieldErrors = fieldErrors(data);
    throw error;
  }
  return data;
}

function targetOf(idOrRecord, payload) {
  if (idOrRecord && typeof idOrRecord === "object") {
    return {
      id: idOrRecord.id,
      payload: payload === undefined ? idOrRecord : payload,
    };
  }
  return { id: idOrRecord, payload };
}

const CUSTOMER_URL = `${API_BASE}/customers/`;
const SERVICE_URL = `${API_BASE}/services/`;
const STAFF_MEMBER_URL = `${API_BASE}/staff_members/`;
const APPOINTMENT_URL = `${API_BASE}/appointments/`;

export function listCustomers() {
  return request(CUSTOMER_URL);
}

export function createCustomer(payload) {
  return request(CUSTOMER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateCustomer(id, payload) {
  const target = targetOf(id, payload);
  return request(`${CUSTOMER_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteCustomer(id) {
  return request(`${CUSTOMER_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listServices() {
  return request(SERVICE_URL);
}

export function createService(payload) {
  return request(SERVICE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateService(id, payload) {
  const target = targetOf(id, payload);
  return request(`${SERVICE_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteService(id) {
  return request(`${SERVICE_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listStaffMembers() {
  return request(STAFF_MEMBER_URL);
}

export function createStaffMember(payload) {
  return request(STAFF_MEMBER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateStaffMember(id, payload) {
  const target = targetOf(id, payload);
  return request(`${STAFF_MEMBER_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteStaffMember(id) {
  return request(`${STAFF_MEMBER_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listAppointments() {
  return request(APPOINTMENT_URL);
}

export function createAppointment(payload) {
  return request(APPOINTMENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateAppointment(id, payload) {
  const target = targetOf(id, payload);
  return request(`${APPOINTMENT_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteAppointment(id) {
  return request(`${APPOINTMENT_URL}${targetOf(id).id}/`, { method: "DELETE" });
}
