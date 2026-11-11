import { useEffect, useState } from "react";

import "./App.css";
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

const loaders = {
  project: listProjects,
  team_member: listTeamMembers,
  task: listTasks,
  task_assignment: listTaskAssignments,
};

const creators = {
  project: createProject,
  team_member: createTeamMember,
  task: createTask,
  task_assignment: createTaskAssignment,
};

const updaters = {
  project: updateProject,
  team_member: updateTeamMember,
  task: updateTask,
  task_assignment: updateTaskAssignment,
};

const deleters = {
  project: deleteProject,
  team_member: deleteTeamMember,
  task: deleteTask,
  task_assignment: deleteTaskAssignment,
};

const resourceNames = ["project", "team_member", "task", "task_assignment"];

export default function App() {
  const [active, setActive] = useState("project");
  const [items, setItems] = useState({ project: [], team_member: [], task: [], task_assignment: [] });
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
            onCreate={(payload) => handleCreate("project", payload)}
            onUpdate={(record, payload) => handleUpdate("project", record, payload)}
            onDelete={(record) => handleDelete("project", record)}
          />
        ) : null}
        {active === "team_member" ? (
          <TeamMemberPage
            items={items.team_member}
            onCreate={(payload) => handleCreate("team_member", payload)}
            onUpdate={(record, payload) => handleUpdate("team_member", record, payload)}
            onDelete={(record) => handleDelete("team_member", record)}
          />
        ) : null}
        {active === "task" ? (
          <TaskPage
            items={items.task}
            onCreate={(payload) => handleCreate("task", payload)}
            onUpdate={(record, payload) => handleUpdate("task", record, payload)}
            onDelete={(record) => handleDelete("task", record)}
          />
        ) : null}
        {active === "task_assignment" ? (
          <TaskAssignmentPage
            items={items.task_assignment}
            onCreate={(payload) => handleCreate("task_assignment", payload)}
            onUpdate={(record, payload) => handleUpdate("task_assignment", record, payload)}
            onDelete={(record) => handleDelete("task_assignment", record)}
          />
        ) : null}
    </main>
  );
}
