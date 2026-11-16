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
const TEAM_MEMBER_URL = `${API_BASE}/team_members/`;
const TASK_URL = `${API_BASE}/tasks/`;
const TASK_ASSIGNMENT_URL = `${API_BASE}/task_assignments/`;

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

export function listTaskAssignments() {
  return request(TASK_ASSIGNMENT_URL);
}

export function createTaskAssignment(payload) {
  return request(TASK_ASSIGNMENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateTaskAssignment(id, payload) {
  const target = targetOf(id, payload);
  return request(`${TASK_ASSIGNMENT_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteTaskAssignment(id) {
  return request(`${TASK_ASSIGNMENT_URL}${targetOf(id).id}/`, { method: "DELETE" });
}
