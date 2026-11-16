// Generated field metadata: forms and inline editors both render from this list.
import {
  listCategories,
  listPaymentMethods,
} from "./api.js";

export const RESOURCE_LABELS = {
  category: "categories",
  payment_method: "payment methods",
  expense: "expenses",
};

export const FIELDS = {
  category: [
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
  ],
  payment_method: [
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
      name: "details",
      type: "text",
      label: "Details",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
  expense: [
    {
      name: "description",
      type: "str",
      label: "Description",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "amount",
      type: "decimal",
      label: "Amount",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "spent_on",
      type: "date",
      label: "Spent on",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "category",
      type: "int",
      label: "Category",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "category",
      default: null,
    },
    {
      name: "payment_method",
      type: "int",
      label: "Payment method",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "payment_method",
      default: null,
    },
  ],
};

// Deterministic label resolution: the related resource's own readable
// fields, never a guessed display field.
export const LABELS = {
  category: ["name"],
  payment_method: ["name"],
};

export const RELATED_API = {
  category: listCategories,
  payment_method: listPaymentMethods,
};
