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

const PRODUCT_URL = `${API_BASE}/products/`;
const SUPPLIER_URL = `${API_BASE}/suppliers/`;
const STOCK_MOVEMENT_URL = `${API_BASE}/stock_movements/`;

export function listProducts() {
  return request(PRODUCT_URL);
}

export function createProduct(payload) {
  return request(PRODUCT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateProduct(id, payload) {
  return request(`${PRODUCT_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteProduct(id) {
  return request(`${PRODUCT_URL}${id}/`, { method: "DELETE" });
}

export function listSuppliers() {
  return request(SUPPLIER_URL);
}

export function createSupplier(payload) {
  return request(SUPPLIER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateSupplier(id, payload) {
  return request(`${SUPPLIER_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteSupplier(id) {
  return request(`${SUPPLIER_URL}${id}/`, { method: "DELETE" });
}

export function listStockMovements() {
  return request(STOCK_MOVEMENT_URL);
}

export function createStockMovement(payload) {
  return request(STOCK_MOVEMENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateStockMovement(id, payload) {
  return request(`${STOCK_MOVEMENT_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteStockMovement(id) {
  return request(`${STOCK_MOVEMENT_URL}${id}/`, { method: "DELETE" });
}
