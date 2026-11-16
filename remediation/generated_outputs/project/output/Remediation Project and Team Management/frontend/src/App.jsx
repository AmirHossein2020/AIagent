import { useState } from "react";

import "./App.css";
import { useResources } from "./crud.js";
import {
  listProjects,
  createProject,
  updateProject,
  deleteProject,
  listTeamMembers,
  createTeamMember,
  updateTeamMember,
  deleteTeamMember,
  listTasks,
  createTask,
  updateTask,
  deleteTask,
  listTaskAssignments,
  createTaskAssignment,
  updateTaskAssignment,
  deleteTaskAssignment,
} from "./api.js";
import ProjectPage from "./pages/ProjectPage.jsx";
import TeamMemberPage from "./pages/TeamMemberPage.jsx";
import TaskPage from "./pages/TaskPage.jsx";
import TaskAssignmentPage from "./pages/TaskAssignmentPage.jsx";

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
const resources = {
  project: { list: listProjects, create: createProject, update: updateProject, remove: deleteProject },
  team_member: { list: listTeamMembers, create: createTeamMember, update: updateTeamMember, remove: deleteTeamMember },
  task: { list: listTasks, create: createTask, update: updateTask, remove: deleteTask },
  task_assignment: { list: listTaskAssignments, create: createTaskAssignment, update: updateTaskAssignment, remove: deleteTaskAssignment },
};

export default function App() {
  const [active, setActive] = useState("project");
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <header className="app__header">
        <h1>Remediation Project and Team Management</h1>
        <p className="app__subtitle">Manage project, team member, task, task assignment in one place.</p>
        <nav className="tabs">
          <button
            key="project"
            type="button"
            className={`tab ${active === "project" ? "tab--active" : ""}`}
            onClick={() => setActive("project")}
          >
            Projects
          </button>
          <button
            key="team_member"
            type="button"
            className={`tab ${active === "team_member" ? "tab--active" : ""}`}
            onClick={() => setActive("team_member")}
          >
            Team_members
          </button>
          <button
            key="task"
            type="button"
            className={`tab ${active === "task" ? "tab--active" : ""}`}
            onClick={() => setActive("task")}
          >
            Tasks
          </button>
          <button
            key="task_assignment"
            type="button"
            className={`tab ${active === "task_assignment" ? "tab--active" : ""}`}
            onClick={() => setActive("task_assignment")}
          >
            Task_assignments
          </button>
        </nav>
      </header>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
        {active === "project" ? (
          <ProjectPage
            items={items.project}
            onCreate={(payload) => create("project", payload)}
            onUpdate={(record, changes) => update("project", record, changes)}
            onDelete={(record) => remove("project", record)}
          />
        ) : null}
        {active === "team_member" ? (
          <TeamMemberPage
            items={items.team_member}
            onCreate={(payload) => create("team_member", payload)}
            onUpdate={(record, changes) => update("team_member", record, changes)}
            onDelete={(record) => remove("team_member", record)}
          />
        ) : null}
        {active === "task" ? (
          <TaskPage
            items={items.task}
            onCreate={(payload) => create("task", payload)}
            onUpdate={(record, changes) => update("task", record, changes)}
            onDelete={(record) => remove("task", record)}
          />
        ) : null}
        {active === "task_assignment" ? (
          <TaskAssignmentPage
            items={items.task_assignment}
            onCreate={(payload) => create("task_assignment", payload)}
            onUpdate={(record, changes) => update("task_assignment", record, changes)}
            onDelete={(record) => remove("task_assignment", record)}
          />
        ) : null}
    </main>
  );
}
