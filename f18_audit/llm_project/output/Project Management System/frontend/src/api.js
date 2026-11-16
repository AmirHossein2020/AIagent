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

const PROJECT_URL = `${API_BASE}/projects/`;
const TASK_URL = `${API_BASE}/tasks/`;
const TEAM_MEMBER_URL = `${API_BASE}/team_members/`;
const ASSIGNMENT_URL = `${API_BASE}/assignments/`;

export function listProjects() {
  return request(PROJECT_URL);
}

export function createProject(payload) {
  return request(PROJECT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateProject(id, payload) {
  const target = targetOf(id, payload);
  return request(`${PROJECT_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteProject(id) {
  return request(`${PROJECT_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listTasks() {
  return request(TASK_URL);
}

export function createTask(payload) {
  return request(TASK_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateTask(id, payload) {
  const target = targetOf(id, payload);
  return request(`${TASK_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteTask(id) {
  return request(`${TASK_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listTeamMembers() {
  return request(TEAM_MEMBER_URL);
}

export function createTeamMember(payload) {
  return request(TEAM_MEMBER_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateTeamMember(id, payload) {
  const target = targetOf(id, payload);
  return request(`${TEAM_MEMBER_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteTeamMember(id) {
  return request(`${TEAM_MEMBER_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listAssignments() {
  return request(ASSIGNMENT_URL);
}

export function createAssignment(payload) {
  return request(ASSIGNMENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateAssignment(id, payload) {
  const target = targetOf(id, payload);
  return request(`${ASSIGNMENT_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteAssignment(id) {
  return request(`${ASSIGNMENT_URL}${targetOf(id).id}/`, { method: "DELETE" });
}
