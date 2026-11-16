// Generated field metadata: forms and inline editors both render from this list.
import {
  listCourses,
  listStudents,
} from "./api.js";

export const RESOURCE_LABELS = {
  course: "courses",
  lesson: "lessons",
  student: "students",
  enrolment: "enrolments",
};

export const FIELDS = {
  course: [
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
      default: "",
    },
  ],
  lesson: [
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
      name: "content",
      type: "text",
      label: "Content",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "order",
      type: "int",
      label: "Order",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "course",
      type: "int",
      label: "Course",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "course",
      default: null,
    },
  ],
  student: [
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
  enrolment: [
    {
      name: "student",
      type: "int",
      label: "Student",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "student",
      default: null,
    },
    {
      name: "course",
      type: "int",
      label: "Course",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "course",
      default: null,
    },
    {
      name: "status",
      type: "str",
      label: "Status",
      required: true,
      choices: ["enrolled", "completed", "dropped"],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
};

// Deterministic label resolution: the related resource's own readable
// fields, never a guessed display field.
export const LABELS = {
  course: ["title"],
  student: ["name", "email"],
};

export const RELATED_API = {
  course: listCourses,
  student: listStudents,
};
