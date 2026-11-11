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

const SPEND_ENTRY_URL = `${API_BASE}/spend_entries/`;
const SPEND_TYPE_URL = `${API_BASE}/spend_types/`;
const PAYMENT_METHOD_URL = `${API_BASE}/payment_methods/`;

export function listSpendEntries() {
  return request(SPEND_ENTRY_URL);
}

export function createSpendEntry(payload) {
  return request(SPEND_ENTRY_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateSpendEntry(id, payload) {
  return request(`${SPEND_ENTRY_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteSpendEntry(id) {
  return request(`${SPEND_ENTRY_URL}${id}/`, { method: "DELETE" });
}

export function listSpendTypes() {
  return request(SPEND_TYPE_URL);
}

export function createSpendType(payload) {
  return request(SPEND_TYPE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateSpendType(id, payload) {
  return request(`${SPEND_TYPE_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteSpendType(id) {
  return request(`${SPEND_TYPE_URL}${id}/`, { method: "DELETE" });
}

export function listPaymentMethods() {
  return request(PAYMENT_METHOD_URL);
}

export function createPaymentMethod(payload) {
  return request(PAYMENT_METHOD_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updatePaymentMethod(id, payload) {
  return request(`${PAYMENT_METHOD_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deletePaymentMethod(id) {
  return request(`${PAYMENT_METHOD_URL}${id}/`, { method: "DELETE" });
}
