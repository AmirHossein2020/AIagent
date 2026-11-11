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
    throw new Error(detail || `Request failed with status ${response.status}`);
  }
  return data;
}

const APPOINTMENT_URL = `${API_BASE}/appointments/`;
const SERVICE_URL = `${API_BASE}/services/`;
const STAFF_MEMBER_URL = `${API_BASE}/staff_members/`;
const CUSTOMER_URL = `${API_BASE}/customers/`;

export function listAppointments() {
  return request(APPOINTMENT_URL);
}

export function createAppointment(payload) {
  return request(APPOINTMENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateAppointment(id, payload) {
  return request(`${APPOINTMENT_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteAppointment(id) {
  return request(`${APPOINTMENT_URL}${id}/`, { method: "DELETE" });
}

export function listServices() {
  return request(SERVICE_URL);
}

export function createService(payload) {
  return request(SERVICE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateService(id, payload) {
  return request(`${SERVICE_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteService(id) {
  return request(`${SERVICE_URL}${id}/`, { method: "DELETE" });
}

export function listStaffMembers() {
  return request(STAFF_MEMBER_URL);
}

export function createStaffMember(payload) {
  return request(STAFF_MEMBER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateStaffMember(id, payload) {
  return request(`${STAFF_MEMBER_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteStaffMember(id) {
  return request(`${STAFF_MEMBER_URL}${id}/`, { method: "DELETE" });
}

export function listCustomers() {
  return request(CUSTOMER_URL);
}

export function createCustomer(payload) {
  return request(CUSTOMER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateCustomer(id, payload) {
  return request(`${CUSTOMER_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteCustomer(id) {
  return request(`${CUSTOMER_URL}${id}/`, { method: "DELETE" });
}
