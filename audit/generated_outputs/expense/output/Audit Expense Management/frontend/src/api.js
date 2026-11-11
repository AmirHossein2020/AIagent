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

const CATEGORY_URL = `${API_BASE}/categories/`;
const PAYMENT_METHOD_URL = `${API_BASE}/payment_methods/`;
const EXPENSE_URL = `${API_BASE}/expenses/`;

export function listCategories() {
  return request(CATEGORY_URL);
}

export function createCategory(payload) {
  return request(CATEGORY_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateCategory(id, payload) {
  return request(`${CATEGORY_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteCategory(id) {
  return request(`${CATEGORY_URL}${id}/`, { method: "DELETE" });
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

export function listExpenses() {
  return request(EXPENSE_URL);
}

export function createExpense(payload) {
  return request(EXPENSE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateExpense(id, payload) {
  return request(`${EXPENSE_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteExpense(id) {
  return request(`${EXPENSE_URL}${id}/`, { method: "DELETE" });
}
