import { useState } from "react";

import "./App.css";
import { APP_SUBTITLE, PAGE_LABELS } from "./appConfig.js";
import { useResources } from "./crud.js";
import {
  listProjects,
  createProject,
  updateProject,
  deleteProject,
  listTasks,
  createTask,
  updateTask,
  deleteTask,
  listTeamMembers,
  createTeamMember,
  updateTeamMember,
  deleteTeamMember,
  listAssignments,
  createAssignment,
  updateAssignment,
  deleteAssignment,
} from "./api.js";
import ProjectPage from "./pages/ProjectPage.jsx";
import TaskPage from "./pages/TaskPage.jsx";
import TeamMemberPage from "./pages/TeamMemberPage.jsx";
import AssignmentPage from "./pages/AssignmentPage.jsx";

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
// The page labels and subtitle come from ./appConfig.js, so application copy
// can change without a second shell implementation.
const resources = {
  project: { list: listProjects, create: createProject, update: updateProject, remove: deleteProject },
  task: { list: listTasks, create: createTask, update: updateTask, remove: deleteTask },
  team_member: { list: listTeamMembers, create: createTeamMember, update: updateTeamMember, remove: deleteTeamMember },
  assignment: { list: listAssignments, create: createAssignment, update: updateAssignment, remove: deleteAssignment },
};

export default function App() {
  const [active, setActive] = useState("project");
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <header className="app__header">
        <h1>Team Project Management</h1>
        <p className="app__subtitle">
          {APP_SUBTITLE || "Manage project, task, team member, assignment in one place."}
        </p>
        <nav className="tabs" aria-label="Sections">
          <button
            key="project"
            type="button"
            className={`tab ${active === "project" ? "tab--active" : ""}`}
            aria-current={active === "project" ? "page" : undefined}
            onClick={() => setActive("project")}
          >
            {PAGE_LABELS["project"] ?? "Projects"}
          </button>
          <button
            key="task"
            type="button"
            className={`tab ${active === "task" ? "tab--active" : ""}`}
            aria-current={active === "task" ? "page" : undefined}
            onClick={() => setActive("task")}
          >
            {PAGE_LABELS["task"] ?? "Tasks"}
          </button>
          <button
            key="team_member"
            type="button"
            className={`tab ${active === "team_member" ? "tab--active" : ""}`}
            aria-current={active === "team_member" ? "page" : undefined}
            onClick={() => setActive("team_member")}
          >
            {PAGE_LABELS["team_member"] ?? "Team_members"}
          </button>
          <button
            key="assignment"
            type="button"
            className={`tab ${active === "assignment" ? "tab--active" : ""}`}
            aria-current={active === "assignment" ? "page" : undefined}
            onClick={() => setActive("assignment")}
          >
            {PAGE_LABELS["assignment"] ?? "Assignments"}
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
        {active === "task" ? (
          <TaskPage
            items={items.task}
            onCreate={(payload) => create("task", payload)}
            onUpdate={(record, changes) => update("task", record, changes)}
            onDelete={(record) => remove("task", record)}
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
        {active === "assignment" ? (
          <AssignmentPage
            items={items.assignment}
            onCreate={(payload) => create("assignment", payload)}
            onUpdate={(record, changes) => update("assignment", record, changes)}
            onDelete={(record) => remove("assignment", record)}
          />
        ) : null}
    </main>
  );
}
