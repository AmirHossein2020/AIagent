import { useState } from 'react';
import { useResources } from './crud.js';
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
} from './api.js';
import ProjectPage from './pages/ProjectPage.jsx';
import TaskPage from './pages/TaskPage.jsx';
import TeamMemberPage from './pages/TeamMemberPage.jsx';
import AssignmentPage from './pages/AssignmentPage.jsx';
import './App.css';

const resources = {
  project: { list: listProjects, create: createProject, update: updateProject, remove: deleteProject },
  task: { list: listTasks, create: createTask, update: updateTask, remove: deleteTask },
  team_member: { list: listTeamMembers, create: createTeamMember, update: updateTeamMember, remove: deleteTeamMember },
  assignment: { list: listAssignments, create: createAssignment, update: updateAssignment, remove: deleteAssignment },
};

export default function App() {
  const [active] = useState('project'); // placeholder for potential navigation
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <h1>Project Management System</h1>
      {error && <p role="alert">{error}</p>}
      <ProjectPage
        items={items.project}
        onCreate={(payload) => create('project', payload)}
        onUpdate={(record, changes) => update('project', record, changes)}
        onDelete={(record) => remove('project', record)}
        onToggle={(record, changes) => update('project', record, changes)}
      />
      <TaskPage
        items={items.task}
        onCreate={(payload) => create('task', payload)}
        onUpdate={(record, changes) => update('task', record, changes)}
        onDelete={(record) => remove('task', record)}
        onToggle={(record, changes) => update('task', record, changes)}
      />
      <TeamMemberPage
        items={items.team_member}
        onCreate={(payload) => create('team_member', payload)}
        onUpdate={(record, changes) => update('team_member', record, changes)}
        onDelete={(record) => remove('team_member', record)}
        onToggle={(record, changes) => update('team_member', record, changes)}
      />
      <AssignmentPage
        items={items.assignment}
        onCreate={(payload) => create('assignment', payload)}
        onUpdate={(record, changes) => update('assignment', record, changes)}
        onDelete={(record) => remove('assignment', record)}
        onToggle={(record, changes) => update('assignment', record, changes)}
      />
    </main>
  );
}