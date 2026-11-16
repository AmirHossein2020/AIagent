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

const COURSE_URL = `${API_BASE}/courses/`;
const LESSON_URL = `${API_BASE}/lessons/`;
const STUDENT_URL = `${API_BASE}/students/`;
const ENROLMENT_URL = `${API_BASE}/enrolments/`;

export function listCourses() {
  return request(COURSE_URL);
}

export function createCourse(payload) {
  return request(COURSE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateCourse(id, payload) {
  const target = targetOf(id, payload);
  return request(`${COURSE_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteCourse(id) {
  return request(`${COURSE_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listLessons() {
  return request(LESSON_URL);
}

export function createLesson(payload) {
  return request(LESSON_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateLesson(id, payload) {
  const target = targetOf(id, payload);
  return request(`${LESSON_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteLesson(id) {
  return request(`${LESSON_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listStudents() {
  return request(STUDENT_URL);
}

export function createStudent(payload) {
  return request(STUDENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateStudent(id, payload) {
  const target = targetOf(id, payload);
  return request(`${STUDENT_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteStudent(id) {
  return request(`${STUDENT_URL}${targetOf(id).id}/`, { method: "DELETE" });
}

export function listEnrolments() {
  return request(ENROLMENT_URL);
}

export function createEnrolment(payload) {
  return request(ENROLMENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateEnrolment(id, payload) {
  const target = targetOf(id, payload);
  return request(`${ENROLMENT_URL}${target.id}/`, { method: "PATCH", body: JSON.stringify(target.payload) });
}

export function deleteEnrolment(id) {
  return request(`${ENROLMENT_URL}${targetOf(id).id}/`, { method: "DELETE" });
}
