const API_BASE = (import.meta.env.VITE_API_BASE ?? "/api").replace(/\/$/, "");
const RESOURCE_URL = `${API_BASE}/todo/`;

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

export function listTodos() {
  return request(RESOURCE_URL);
}

export function createTodo(payload) {
  return request(RESOURCE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateTodo(id, payload) {
  return request(`${RESOURCE_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteTodo(id) {
  return request(`${RESOURCE_URL}${id}/`, { method: "DELETE" });
}
