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
const MENU_ITEM_URL = `${API_BASE}/menu_items/`;
const CUSTOMER_URL = `${API_BASE}/customers/`;
const ORDER_URL = `${API_BASE}/orders/`;
const ORDER_ITEM_URL = `${API_BASE}/order_items/`;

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

export function listMenuItems() {
  return request(MENU_ITEM_URL);
}

export function createMenuItem(payload) {
  return request(MENU_ITEM_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateMenuItem(id, payload) {
  const target = targetOf(id, payload);
  return request(`${MENU_ITEM_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteMenuItem(id) {
  return request(`${MENU_ITEM_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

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

export function listOrders() {
  return request(ORDER_URL);
}

export function createOrder(payload) {
  return request(ORDER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateOrder(id, payload) {
  const target = targetOf(id, payload);
  return request(`${ORDER_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteOrder(id) {
  return request(`${ORDER_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listOrderItems() {
  return request(ORDER_ITEM_URL);
}

export function createOrderItem(payload) {
  return request(ORDER_ITEM_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateOrderItem(id, payload) {
  const target = targetOf(id, payload);
  return request(`${ORDER_ITEM_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteOrderItem(id) {
  return request(`${ORDER_ITEM_URL}${targetOf(id).id}/`, { method: "DELETE" });
}
