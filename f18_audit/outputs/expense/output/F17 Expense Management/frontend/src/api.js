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
  const target = targetOf(id, payload);
  return request(`${CATEGORY_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteCategory(id) {
  return request(`${CATEGORY_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listPaymentMethods() {
  return request(PAYMENT_METHOD_URL);
}

export function createPaymentMethod(payload) {
  return request(PAYMENT_METHOD_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updatePaymentMethod(id, payload) {
  const target = targetOf(id, payload);
  return request(`${PAYMENT_METHOD_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deletePaymentMethod(id) {
  return request(`${PAYMENT_METHOD_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listExpenses() {
  return request(EXPENSE_URL);
}

export function createExpense(payload) {
  return request(EXPENSE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateExpense(id, payload) {
  const target = targetOf(id, payload);
  return request(`${EXPENSE_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteExpense(id) {
  return request(`${EXPENSE_URL}${targetOf(id).id}/`, { method: "DELETE" });
}
