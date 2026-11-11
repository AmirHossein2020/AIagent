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

const COURSE_URL = `${API_BASE}/courses/`;
const LESSON_URL = `${API_BASE}/lessons/`;
const STUDENT_URL = `${API_BASE}/students/`;
const ENROLLMENT_URL = `${API_BASE}/enrollments/`;

export function listCourses() {
  return request(COURSE_URL);
}

export function createCourse(payload) {
  return request(COURSE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateCourse(id, payload) {
  return request(`${COURSE_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteCourse(id) {
  return request(`${COURSE_URL}${id}/`, { method: "DELETE" });
}

export function listLessons() {
  return request(LESSON_URL);
}

export function createLesson(payload) {
  return request(LESSON_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateLesson(id, payload) {
  return request(`${LESSON_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteLesson(id) {
  return request(`${LESSON_URL}${id}/`, { method: "DELETE" });
}

export function listStudents() {
  return request(STUDENT_URL);
}

export function createStudent(payload) {
  return request(STUDENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateStudent(id, payload) {
  return request(`${STUDENT_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteStudent(id) {
  return request(`${STUDENT_URL}${id}/`, { method: "DELETE" });
}

export function listEnrollments() {
  return request(ENROLLMENT_URL);
}

export function createEnrollment(payload) {
  return request(ENROLLMENT_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function updateEnrollment(id, payload) {
  return request(`${ENROLLMENT_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteEnrollment(id) {
  return request(`${ENROLLMENT_URL}${id}/`, { method: "DELETE" });
}
