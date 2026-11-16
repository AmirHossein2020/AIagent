// Generated field metadata: forms and inline editors both render from this list.
import {
  listProjects,
  listTasks,
  listTeamMembers,
} from "./api.js";

export const RESOURCE_LABELS = {
  project: "projects",
  task: "tasks",
  team_member: "team members",
  assignment: "assignments",
};

export const FIELDS = {
  project: [
    {
      name: "name",
      type: "str",
      label: "Name",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "description",
      type: "text",
      label: "Description",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "status",
      type: "str",
      label: "Status",
      required: true,
      choices: ["planned", "in_progress", "completed", "on_hold"],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
  task: [
    {
      name: "title",
      type: "str",
      label: "Title",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "description",
      type: "text",
      label: "Description",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "priority",
      type: "str",
      label: "Priority",
      required: true,
      choices: ["low", "medium", "high", "critical"],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "due_date",
      type: "date",
      label: "Due date",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "project",
      type: "str",
      label: "Project",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "project",
      default: null,
    },
  ],
  team_member: [
    {
      name: "first_name",
      type: "str",
      label: "First name",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "last_name",
      type: "str",
      label: "Last name",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "email",
      type: "str",
      label: "Email",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
  assignment: [
    {
      name: "task",
      type: "str",
      label: "Task",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "task",
      default: null,
    },
    {
      name: "team_member",
      type: "str",
      label: "Team member",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "team_member",
      default: null,
    },
    {
      name: "assigned_at",
      type: "datetime",
      label: "Assigned at",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
};

// Deterministic label resolution: the related resource's own readable
// fields, never a guessed display field.
export const LABELS = {
  project: ["name", "status"],
  task: ["title", "priority"],
  team_member: ["first_name", "last_name"],
};

export const RELATED_API = {
  project: listProjects,
  task: listTasks,
  team_member: listTeamMembers,
};
