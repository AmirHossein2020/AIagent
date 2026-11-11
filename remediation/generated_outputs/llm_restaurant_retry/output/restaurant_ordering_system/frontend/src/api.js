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
  return request(`${CATEGORY_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteCategory(id) {
  return request(`${CATEGORY_URL}${id}/`, { method: "DELETE" });
}

export function listMenuItems() {
  return request(MENU_ITEM_URL);
}

export function createMenuItem(payload) {
  return request(MENU_ITEM_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateMenuItem(id, payload) {
  return request(`${MENU_ITEM_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteMenuItem(id) {
  return request(`${MENU_ITEM_URL}${id}/`, { method: "DELETE" });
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

export function listOrders() {
  return request(ORDER_URL);
}

export function createOrder(payload) {
  return request(ORDER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateOrder(id, payload) {
  return request(`${ORDER_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteOrder(id) {
  return request(`${ORDER_URL}${id}/`, { method: "DELETE" });
}

export function listOrderItems() {
  return request(ORDER_ITEM_URL);
}

export function createOrderItem(payload) {
  return request(ORDER_ITEM_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateOrderItem(id, payload) {
  return request(`${ORDER_ITEM_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteOrderItem(id) {
  return request(`${ORDER_ITEM_URL}${id}/`, { method: "DELETE" });
}
