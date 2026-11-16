// Pure field-value helpers shared by every generated form and inline editor.
//
// This module has no imports, so it can be exercised with plain Node and the
// same code path is used by the create form and the inline editor.

const INTEGER = /^-?\d+$/;
const NUMBER = /^-?(?:\d+(?:\.\d+)?|\.\d+)$/;
const DATE_ONLY = /^\d{4}-\d{2}-\d{2}$/;

export function isBlank(value) {
  if (value === null || value === undefined) {
    return true;
  }
  return typeof value === "string" && value.trim() === "";
}

// A relation value is always the related record's canonical primary key, never
// the DOM string used by a <select>.
export function canonicalId(value) {
  if (value === null || value === undefined || value === "") {
    return null;
  }
  if (typeof value === "object") {
    return canonicalId(value.id);
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }
  return String(value);
}

export function fieldInitial(field) {
  if (field.relation === "m2m") {
    return [];
  }
  if (field.relation === "fk") {
    return "";
  }
  if (field.type === "bool") {
    return field.default === true;
  }
  if (field.type === "int" || field.type === "float" || field.type === "decimal") {
    // An untouched optional number stays empty and is submitted as null; only
    // an explicit default fills it in.
    return field.default === null || field.default === undefined ? "" : String(field.default);
  }
  if (field.default !== null && field.default !== undefined) {
    return String(field.default);
  }
  if (field.choices && field.choices.length) {
    return String(field.choices[0]);
  }
  return "";
}

export function initialValues(fields) {
  const values = {};
  for (const field of fields) {
    values[field.name] = fieldInitial(field);
  }
  return values;
}

function pad(value) {
  return String(value).padStart(2, "0");
}

// API ISO datetime -> the browser-local value a datetime-local input expects.
export function toLocalInputValue(value) {
  if (isBlank(value)) {
    return "";
  }
  const parsed = new Date(String(value));
  if (Number.isNaN(parsed.getTime())) {
    return "";
  }
  return (
    `${parsed.getFullYear()}-${pad(parsed.getMonth() + 1)}-${pad(parsed.getDate())}` +
    `T${pad(parsed.getHours())}:${pad(parsed.getMinutes())}`
  );
}

export function toDateInputValue(value) {
  if (isBlank(value)) {
    return "";
  }
  return String(value).slice(0, 10);
}

// Browser-local datetime string -> timezone-aware ISO instant.
//
// `new Date("2026-11-16T09:00")` is parsed as local time (ECMAScript 2016+), so
// the instant follows the browser's zone, including daylight-saving offsets. No
// timezone is hardcoded and an ISO value is never converted twice.
export function toApiDateTime(value) {
  if (isBlank(value)) {
    return null;
  }
  const parsed = new Date(String(value));
  if (Number.isNaN(parsed.getTime())) {
    return null;
  }
  return parsed.toISOString();
}

export function fromRecord(fields, record) {
  const values = {};
  for (const field of fields) {
    const raw = record ? record[field.name] : undefined;
    if (field.relation === "m2m") {
      values[field.name] = Array.isArray(raw)
        ? raw.map((entry) => canonicalId(entry)).filter((entry) => entry !== null)
        : [];
    } else if (field.relation === "fk") {
      values[field.name] = raw === null || raw === undefined ? "" : canonicalId(raw);
    } else if (field.type === "datetime") {
      values[field.name] = toLocalInputValue(raw);
    } else if (field.type === "date") {
      values[field.name] = toDateInputValue(raw);
    } else if (field.type === "bool") {
      values[field.name] = raw === true;
    } else if (field.type === "int" || field.type === "float" || field.type === "decimal") {
      values[field.name] = raw === null || raw === undefined ? "" : String(raw);
    } else {
      values[field.name] = raw === null || raw === undefined ? "" : String(raw);
    }
  }
  return values;
}

export function fieldPayload(field, raw) {
  if (field.relation === "m2m") {
    if (!Array.isArray(raw)) {
      return [];
    }
    return raw.map((entry) => canonicalId(entry)).filter((entry) => entry !== null);
  }
  if (field.relation === "fk") {
    return isBlank(raw) ? null : canonicalId(raw);
  }
  if (field.type === "bool") {
    return raw === true;
  }
  if (field.type === "datetime") {
    return toApiDateTime(raw);
  }
  if (field.type === "date") {
    if (isBlank(raw)) {
      return null;
    }
    const text = String(raw).slice(0, 10);
    return DATE_ONLY.test(text) ? text : null;
  }
  if (field.type === "int") {
    if (isBlank(raw)) {
      return null;
    }
    const text = String(raw).trim();
    return INTEGER.test(text) ? Number(text) : null;
  }
  if (field.type === "float" || field.type === "decimal") {
    if (isBlank(raw)) {
      return null;
    }
    // Keep the user's digits (DRF parses a decimal string): "12.50" stays
    // "12.50" instead of being rounded through a float.
    return String(raw).trim();
  }
  if (field.choices && field.choices.length) {
    return isBlank(raw) ? "" : String(raw);
  }
  const text = raw === null || raw === undefined ? "" : String(raw);
  return text;
}

export function toPayload(fields, values) {
  const payload = {};
  for (const field of fields) {
    payload[field.name] = fieldPayload(field, values ? values[field.name] : undefined);
  }
  return payload;
}

export function validateValues(fields, values) {
  const errors = {};
  for (const field of fields) {
    const raw = values ? values[field.name] : undefined;
    if (field.type === "bool" && field.relation === "") {
      continue;
    }
    const required = field.required === true && field.relation !== "m2m";
    if (isBlank(raw) || (field.relation === "m2m" && Array.isArray(raw) && raw.length === 0)) {
      if (required) {
        errors[field.name] = `${field.label} is required.`;
      }
      continue;
    }
    if (field.relation) {
      continue;
    }
    const text = String(raw).trim();
    if (field.type === "int" && !INTEGER.test(text)) {
      errors[field.name] = `${field.label} must be a whole number.`;
    } else if ((field.type === "float" || field.type === "decimal") && !NUMBER.test(text)) {
      errors[field.name] = `${field.label} must be a number.`;
    } else if (field.type === "date" && !DATE_ONLY.test(text)) {
      errors[field.name] = `${field.label} must be a date.`;
    } else if (field.type === "datetime" && Number.isNaN(new Date(text).getTime())) {
      errors[field.name] = `${field.label} must be a date and time.`;
    } else if (field.choices && field.choices.length && !field.choices.map(String).includes(text)) {
      errors[field.name] = `${field.label} must be one of: ${field.choices.join(", ")}.`;
    }
  }
  return errors;
}

export function firstFieldError(errors) {
  const keys = Object.keys(errors || {});
  return keys.length ? errors[keys[0]] : "";
}

export function labelFor(labelFields, record) {
  if (!record) {
    return "";
  }
  const parts = [];
  for (const name of labelFields || []) {
    const value = record[name];
    if (value === null || value === undefined) {
      continue;
    }
    const text = String(value).trim();
    if (text) {
      parts.push(text);
    }
  }
  if (parts.length) {
    return parts.join(" · ");
  }
  return record.id === null || record.id === undefined ? "(unnamed)" : `#${record.id}`;
}

export function displayValue(field, value) {
  if (field.relation === "m2m") {
    return Array.isArray(value) && value.length ? value.join(", ") : "—";
  }
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  if (field.type === "bool") {
    return value === true ? "Yes" : "No";
  }
  if (field.type === "datetime") {
    const parsed = new Date(String(value));
    return Number.isNaN(parsed.getTime()) ? String(value) : parsed.toLocaleString();
  }
  if (field.type === "date") {
    return String(value).slice(0, 10);
  }
  return String(value);
}

// A field's own error from a rejected request, so the message lands on the input
// instead of only in the global alert.
export function errorsFrom(error) {
  const source = error && typeof error === "object" ? error.fieldErrors : null;
  if (!source || typeof source !== "object") {
    return {};
  }
  const errors = {};
  for (const [name, messages] of Object.entries(source)) {
    const text = Array.isArray(messages) ? messages.join(" ") : String(messages);
    if (text) {
      errors[name] = text;
    }
  }
  return errors;
}
