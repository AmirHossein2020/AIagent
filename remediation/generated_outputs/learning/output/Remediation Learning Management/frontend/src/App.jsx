import { useState } from "react";

import "./App.css";
import { useResources } from "./crud.js";
import {
  listCourses,
  createCourse,
  updateCourse,
  deleteCourse,
  listLessons,
  createLesson,
  updateLesson,
  deleteLesson,
  listStudents,
  createStudent,
  updateStudent,
  deleteStudent,
  listEnrollments,
  createEnrollment,
  updateEnrollment,
  deleteEnrollment,
} from "./api.js";
import CoursePage from "./pages/CoursePage.jsx";
import LessonPage from "./pages/LessonPage.jsx";
import StudentPage from "./pages/StudentPage.jsx";
import EnrollmentPage from "./pages/EnrollmentPage.jsx";

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
const resources = {
  course: { list: listCourses, create: createCourse, update: updateCourse, remove: deleteCourse },
  lesson: { list: listLessons, create: createLesson, update: updateLesson, remove: deleteLesson },
  student: { list: listStudents, create: createStudent, update: updateStudent, remove: deleteStudent },
  enrollment: { list: listEnrollments, create: createEnrollment, update: updateEnrollment, remove: deleteEnrollment },
};

export default function App() {
  const [active, setActive] = useState("course");
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <header className="app__header">
        <h1>Remediation Learning Management</h1>
        <p className="app__subtitle">Manage course, lesson, student, enrollment in one place.</p>
        <nav className="tabs">
          <button
            key="course"
            type="button"
            className={`tab ${active === "course" ? "tab--active" : ""}`}
            onClick={() => setActive("course")}
          >
            Courses
          </button>
          <button
            key="lesson"
            type="button"
            className={`tab ${active === "lesson" ? "tab--active" : ""}`}
            onClick={() => setActive("lesson")}
          >
            Lessons
          </button>
          <button
            key="student"
            type="button"
            className={`tab ${active === "student" ? "tab--active" : ""}`}
            onClick={() => setActive("student")}
          >
            Students
          </button>
          <button
            key="enrollment"
            type="button"
            className={`tab ${active === "enrollment" ? "tab--active" : ""}`}
            onClick={() => setActive("enrollment")}
          >
            Enrollments
          </button>
        </nav>
      </header>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
        {active === "course" ? (
          <CoursePage
            items={items.course}
            onCreate={(payload) => create("course", payload)}
            onUpdate={(record, changes) => update("course", record, changes)}
            onDelete={(record) => remove("course", record)}
          />
        ) : null}
        {active === "lesson" ? (
          <LessonPage
            items={items.lesson}
            onCreate={(payload) => create("lesson", payload)}
            onUpdate={(record, changes) => update("lesson", record, changes)}
            onDelete={(record) => remove("lesson", record)}
          />
        ) : null}
        {active === "student" ? (
          <StudentPage
            items={items.student}
            onCreate={(payload) => create("student", payload)}
            onUpdate={(record, changes) => update("student", record, changes)}
            onDelete={(record) => remove("student", record)}
          />
        ) : null}
        {active === "enrollment" ? (
          <EnrollmentPage
            items={items.enrollment}
            onCreate={(payload) => create("enrollment", payload)}
            onUpdate={(record, changes) => update("enrollment", record, changes)}
            onDelete={(record) => remove("enrollment", record)}
          />
        ) : null}
    </main>
  );
}
