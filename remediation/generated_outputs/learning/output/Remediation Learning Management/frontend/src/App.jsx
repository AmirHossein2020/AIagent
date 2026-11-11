import { useEffect, useState } from "react";

import "./App.css";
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

const loaders = {
  course: listCourses,
  lesson: listLessons,
  student: listStudents,
  enrollment: listEnrollments,
};

const creators = {
  course: createCourse,
  lesson: createLesson,
  student: createStudent,
  enrollment: createEnrollment,
};

const updaters = {
  course: updateCourse,
  lesson: updateLesson,
  student: updateStudent,
  enrollment: updateEnrollment,
};

const deleters = {
  course: deleteCourse,
  lesson: deleteLesson,
  student: deleteStudent,
  enrollment: deleteEnrollment,
};

const resourceNames = ["course", "lesson", "student", "enrollment"];

export default function App() {
  const [active, setActive] = useState("course");
  const [items, setItems] = useState({ course: [], lesson: [], student: [], enrollment: [] });
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    Promise.all(
      resourceNames.map((name) =>
        loaders[name]().then((data) => [name, Array.isArray(data) ? data : data.results ?? []])
      )
    )
      .then((entries) => {
        if (alive) {
          setItems((current) => ({ ...current, ...Object.fromEntries(entries) }));
        }
      })
      .catch((loadError) => {
        if (alive) {
          setError(loadError.message || "Could not load records from the API.");
        }
      });
    return () => {
      alive = false;
    };
  }, []);

  async function handleCreate(resource, payload) {
    const created = await creators[resource](payload);
    setItems((current) => ({ ...current, [resource]: [created, ...current[resource]] }));
  }

  async function handleUpdate(resource, record, payload) {
    const updated = await updaters[resource](record.id, payload);
    setItems((current) => ({
      ...current,
      [resource]: current[resource].map((entry) => (entry.id === updated.id ? updated : entry)),
    }));
  }

  async function handleDelete(resource, record) {
    await deleters[resource](record.id);
    setItems((current) => ({
      ...current,
      [resource]: current[resource].filter((entry) => entry.id !== record.id),
    }));
  }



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
            onCreate={(payload) => handleCreate("course", payload)}
            onUpdate={(record, payload) => handleUpdate("course", record, payload)}
            onDelete={(record) => handleDelete("course", record)}
          />
        ) : null}
        {active === "lesson" ? (
          <LessonPage
            items={items.lesson}
            onCreate={(payload) => handleCreate("lesson", payload)}
            onUpdate={(record, payload) => handleUpdate("lesson", record, payload)}
            onDelete={(record) => handleDelete("lesson", record)}
          />
        ) : null}
        {active === "student" ? (
          <StudentPage
            items={items.student}
            onCreate={(payload) => handleCreate("student", payload)}
            onUpdate={(record, payload) => handleUpdate("student", record, payload)}
            onDelete={(record) => handleDelete("student", record)}
          />
        ) : null}
        {active === "enrollment" ? (
          <EnrollmentPage
            items={items.enrollment}
            onCreate={(payload) => handleCreate("enrollment", payload)}
            onUpdate={(record, payload) => handleUpdate("enrollment", record, payload)}
            onDelete={(record) => handleDelete("enrollment", record)}
          />
        ) : null}
    </main>
  );
}
