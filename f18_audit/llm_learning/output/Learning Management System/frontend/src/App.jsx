import './App.css';
import { useState } from 'react';
import { useResources } from './crud.js';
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
} from './api.js';
import CoursePage from './pages/CoursePage.jsx';
import LessonPage from './pages/LessonPage.jsx';
import StudentPage from './pages/StudentPage.jsx';
import EnrolmentPage from './pages/EnrolmentPage.jsx';

const resources = {
  course: { list: listCourses, create: createCourse, update: updateCourse, remove: deleteCourse },
  lesson: { list: listLessons, create: createLesson, update: updateLesson, remove: deleteLesson },
  student: { list: listStudents, create: createStudent, update: updateStudent, remove: deleteStudent },
  enrolment: { list: listEnrolments, create: createEnrolment, update: updateEnrolment, remove: deleteEnrolment },
};

export default function App() {
  const [active, setActive] = useState('course');
  const { items, error, create, update, remove } = useResources(resources);

  const onCreate = (type, payload) => create(type, payload);
  const onUpdate = (type, record, changes) => update(type, record, changes);
  const onDelete = (type, record) => remove(type, record);

  const renderPage = () => {
    switch (active) {
      case 'course':
        return (
          <CoursePage
            items={items.course}
            onCreate={(payload) => onCreate('course', payload)}
            onUpdate={(record, changes) => onUpdate('course', record, changes)}
            onDelete={(record) => onDelete('course', record)}
            onToggle={() => {}}
          />
        );
      case 'lesson':
        return (
          <LessonPage
            items={items.lesson}
            onCreate={(payload) => onCreate('lesson', payload)}
            onUpdate={(record, changes) => onUpdate('lesson', record, changes)}
            onDelete={(record) => onDelete('lesson', record)}
            onToggle={() => {}}
          />
        );
      case 'student':
        return (
          <StudentPage
            items={items.student}
            onCreate={(payload) => onCreate('student', payload)}
            onUpdate={(record, changes) => onUpdate('student', record, changes)}
            onDelete={(record) => onDelete('student', record)}
            onToggle={() => {}}
          />
        );
      case 'enrolment':
        return (
          <EnrolmentPage
            items={items.enrolment}
            onCreate={(payload) => onCreate('enrolment', payload)}
            onUpdate={(record, changes) => onUpdate('enrolment', record, changes)}
            onDelete={(record) => onDelete('enrolment', record)}
            onToggle={() => {}}
          />
        );
      default:
        return null;
    }
  };

  return (
    <div className="app">
      <h1>Learning Management System</h1>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <nav className="nav">
        <button type="button" onClick={() => setActive('course')}>Course</button>
        <button type="button" onClick={() => setActive('lesson')}>Lesson</button>
        <button type="button" onClick={() => setActive('student')}>Student</button>
        <button type="button" onClick={() => setActive('enrolment')}>Enrolment</button>
      </nav>
      <main>{renderPage()}</main>
    </div>
  );
}