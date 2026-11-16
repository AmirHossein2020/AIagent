// Generated field metadata: forms and inline editors both render from this list.
import {
  listAuthors,
  listBooks,
  listMembers,
} from "./api.js";

export const RESOURCE_LABELS = {
  author: "authors",
  book: "books",
  member: "members",
  loan: "loans",
};

export const FIELDS = {
  author: [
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
      name: "bio",
      type: "text",
      label: "Bio",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
  book: [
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
      name: "isbn",
      type: "str",
      label: "Isbn",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "published_year",
      type: "int",
      label: "Published year",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "authors",
      type: "int",
      label: "Authors",
      required: false,
      choices: [],
      relation: "m2m",
      relatedTo: "author",
      default: null,
    },
  ],
  member: [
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
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "joined_on",
      type: "date",
      label: "Joined on",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
  loan: [
    {
      name: "book",
      type: "int",
      label: "Book",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "book",
      default: null,
    },
    {
      name: "member",
      type: "int",
      label: "Member",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "member",
      default: null,
    },
    {
      name: "borrowed_at",
      type: "datetime",
      label: "Borrowed at",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "due_at",
      type: "datetime",
      label: "Due at",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "returned_at",
      type: "datetime",
      label: "Returned at",
      required: false,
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
  author: ["name"],
  book: ["title", "isbn"],
  member: ["name", "email"],
};

export const RELATED_API = {
  author: listAuthors,
  book: listBooks,
  member: listMembers,
};
