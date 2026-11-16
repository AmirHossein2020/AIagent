// Generated field metadata: forms and inline editors both render from this list.
import {
  listProducts,
  listSuppliers,
} from "./api.js";

export const RESOURCE_LABELS = {
  product: "products",
  supplier: "suppliers",
  stock_movement: "stock movements",
};

export const FIELDS = {
  product: [
    {
      name: "sku",
      type: "str",
      label: "Sku",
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
      name: "quantity",
      type: "int",
      label: "Quantity",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
  ],
  supplier: [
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
  stock_movement: [
    {
      name: "product",
      type: "int",
      label: "Product",
      required: true,
      choices: [],
      relation: "fk",
      relatedTo: "product",
      default: null,
    },
    {
      name: "supplier",
      type: "int",
      label: "Supplier",
      required: false,
      choices: [],
      relation: "fk",
      relatedTo: "supplier",
      default: null,
    },
    {
      name: "quantity",
      type: "int",
      label: "Quantity",
      required: true,
      choices: [],
      relation: "",
      relatedTo: "",
      default: null,
    },
    {
      name: "timestamp",
      type: "datetime",
      label: "Timestamp",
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
  product: ["sku"],
  supplier: ["name"],
};

export const RELATED_API = {
  product: listProducts,
  supplier: listSuppliers,
};
