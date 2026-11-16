import { useState } from "react";

import "./App.css";
import { APP_SUBTITLE, PAGE_LABELS } from "./appConfig.js";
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
  listEnrolments,
  createEnrolment,
  updateEnrolment,
  deleteEnrolment,
} from "./api.js";
import CoursePage from "./pages/CoursePage.jsx";
import LessonPage from "./pages/LessonPage.jsx";
import StudentPage from "./pages/StudentPage.jsx";
import EnrolmentPage from "./pages/EnrolmentPage.jsx";

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
// The page labels and subtitle come from ./appConfig.js, so application copy
// can change without a second shell implementation.
const resources = {
  course: { list: listCourses, create: createCourse, update: updateCourse, remove: deleteCourse },
  lesson: { list: listLessons, create: createLesson, update: updateLesson, remove: deleteLesson },
  student: { list: listStudents, create: createStudent, update: updateStudent, remove: deleteStudent },
  enrolment: { list: listEnrolments, create: createEnrolment, update: updateEnrolment, remove: deleteEnrolment },
};

export default function App() {
  const [active, setActive] = useState("course");
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <header className="app__header">
        <h1>Learning Management System</h1>
        <p className="app__subtitle">
          {APP_SUBTITLE || "Manage course, lesson, student, enrolment in one place."}
        </p>
        <nav className="tabs" aria-label="Sections">
          <button
            key="course"
            type="button"
            className={`tab ${active === "course" ? "tab--active" : ""}`}
            aria-current={active === "course" ? "page" : undefined}
            onClick={() => setActive("course")}
          >
            {PAGE_LABELS["course"] ?? "Courses"}
          </button>
          <button
            key="lesson"
            type="button"
            className={`tab ${active === "lesson" ? "tab--active" : ""}`}
            aria-current={active === "lesson" ? "page" : undefined}
            onClick={() => setActive("lesson")}
          >
            {PAGE_LABELS["lesson"] ?? "Lessons"}
          </button>
          <button
            key="student"
            type="button"
            className={`tab ${active === "student" ? "tab--active" : ""}`}
            aria-current={active === "student" ? "page" : undefined}
            onClick={() => setActive("student")}
          >
            {PAGE_LABELS["student"] ?? "Students"}
          </button>
          <button
            key="enrolment"
            type="button"
            className={`tab ${active === "enrolment" ? "tab--active" : ""}`}
            aria-current={active === "enrolment" ? "page" : undefined}
            onClick={() => setActive("enrolment")}
          >
            {PAGE_LABELS["enrolment"] ?? "Enrolments"}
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
        {active === "enrolment" ? (
          <EnrolmentPage
            items={items.enrolment}
            onCreate={(payload) => create("enrolment", payload)}
            onUpdate={(record, changes) => update("enrolment", record, changes)}
            onDelete={(record) => remove("enrolment", record)}
          />
        ) : null}
    </main>
  );
}
