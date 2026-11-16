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

const AUTHOR_URL = `${API_BASE}/authors/`;
const BOOK_URL = `${API_BASE}/books/`;
const MEMBER_URL = `${API_BASE}/members/`;
const LOAN_URL = `${API_BASE}/loans/`;

export function listAuthors() {
  return request(AUTHOR_URL);
}

export function createAuthor(payload) {
  return request(AUTHOR_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateAuthor(id, payload) {
  const target = targetOf(id, payload);
  return request(`${AUTHOR_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteAuthor(id) {
  return request(`${AUTHOR_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listBooks() {
  return request(BOOK_URL);
}

export function createBook(payload) {
  return request(BOOK_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateBook(id, payload) {
  const target = targetOf(id, payload);
  return request(`${BOOK_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteBook(id) {
  return request(`${BOOK_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listMembers() {
  return request(MEMBER_URL);
}

export function createMember(payload) {
  return request(MEMBER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateMember(id, payload) {
  const target = targetOf(id, payload);
  return request(`${MEMBER_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteMember(id) {
  return request(`${MEMBER_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listLoans() {
  return request(LOAN_URL);
}

export function createLoan(payload) {
  return request(LOAN_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateLoan(id, payload) {
  const target = targetOf(id, payload);
  return request(`${LOAN_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteLoan(id) {
  return request(`${LOAN_URL}${targetOf(id).id}/`, { method: "DELETE" });
}
