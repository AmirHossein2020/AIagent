// Generated field metadata: forms and inline editors both render from this list.
import {
  listCategories,
  listCustomers,
  listMenuItems,
  listOrders,
} from "./api.js";

export const RESOURCE_LABELS = {
  category: "categories",
  menu_item: "menu items",
  customer: "customers",
  order: "orders",
  order_item: "order items",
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
  menu_item: [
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
      name: "price",
      type: "decimal",
      label: "Price",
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
      name: "available",
      type: "bool",
      label: "Available",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: true,
    },
  ],
  customer: [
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
      name: "phone",
      type: "str",
      label: "Phone",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
  order: [
    {
      name: "customer",
      type: "int",
      label: "Customer",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "customer",
      default: null,
    },
    {
      name: "status",
      type: "str",
      label: "Status",
      required: false,
      choices: ["open", "preparing", "served", "paid"],
      relation: "",
      relatedTo: "",
      default: "open",
    },
    {
      name: "placed_at",
      type: "datetime",
      label: "Placed at",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
  order_item: [
    {
      name: "order",
      type: "int",
      label: "Order",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "order",
      default: null,
    },
    {
      name: "menu_item",
      type: "int",
      label: "Menu item",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "menu_item",
      default: null,
    },
    {
      name: "quantity",
      type: "int",
      label: "Quantity",
      required: false,
      choices: [],
      relation: "",
      relatedTo: "",
      default: 1,
    },
    {
      name: "unit_price",
      type: "decimal",
      label: "Unit price",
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
  category: ["name"],
  customer: ["name", "phone"],
  order: ["status"],
  menu_item: ["name"],
};

export const RELATED_API = {
  category: listCategories,
  customer: listCustomers,
  order: listOrders,
  menu_item: listMenuItems,
};
