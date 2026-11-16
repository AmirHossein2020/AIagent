"""Deterministic frontend field runtime (F18).

Generated applications import these modules so that a create form and an inline
editor share one definition of every field:

* ``fieldValues.js``  — pure value helpers (initial state, payload normalisation,
  datetime conversion, validation, display). No imports, so Node can unit-test it.
* ``relationStore.js`` — option cache for ForeignKey/ManyToMany selectors, loaded
  through the related resource's list endpoint.
* ``fields.js``       — React controls driven by field metadata (one control per
  field type, used by both the form and the inline editor).
* ``resourceStatus.js`` — per-resource load status, so a list can show a loading
  state instead of a false empty state.

``fieldSchema.js`` is generated per project (it is derived from the contract).
"""

FIELD_VALUES_SOURCE = '''// Pure field-value helpers shared by every generated form and inline editor.
//
// This module has no imports, so it can be exercised with plain Node and the
// same code path is used by the create form and the inline editor.

const INTEGER = /^-?\\d+$/;
const NUMBER = /^-?(?:\\d+(?:\\.\\d+)?|\\.\\d+)$/;
const DATE_ONLY = /^\\d{4}-\\d{2}-\\d{2}$/;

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
  if (field.default !== null && field.default !== undefined) {
    return String(field.default);
  }
  if (field.choices && field.choices.length) {
    // A required choice starts on its first option, so its <select> is never
    // submitted empty; an optional one starts unset.
    return field.required ? String(field.choices[0]) : "";
  }
  // An untouched optional number stays empty and is submitted as null; only an
  // explicit default fills it in.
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
'''


RESOURCE_STATUS_SOURCE = '''// Per-resource load status, so a list never shows "no records yet" while the
// request is still in flight.
import { useEffect, useState } from "react";

const state = new Map();
const listeners = new Set();

export function setResourceStatus(name, status, message = "") {
  state.set(name, { status, message });
  for (const listener of Array.from(listeners)) {
    listener();
  }
}

export function getResourceStatus(name) {
  return state.get(name) || { status: "loading", message: "" };
}

export function ensureResourceStatus(names) {
  let changed = false;
  for (const name of names) {
    if (!state.has(name)) {
      state.set(name, { status: "loading", message: "" });
      changed = true;
    }
  }
  if (changed) {
    for (const listener of Array.from(listeners)) {
      listener();
    }
  }
}

export function subscribeResourceStatus(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useResourceStatus(name) {
  const [snapshot, setSnapshot] = useState(() => getResourceStatus(name));
  useEffect(() => {
    const sync = () => setSnapshot(getResourceStatus(name));
    const unsubscribe = subscribeResourceStatus(sync);
    sync();
    return unsubscribe;
  }, [name]);
  return snapshot;
}
'''


RELATION_STORE_SOURCE = '''// Option cache for ForeignKey / ManyToMany selectors.
//
// Options come from the related resource's own list endpoint, so a selector
// shows real records instead of asking the user for a database id. Every
// selector for the same resource shares one request, and the cache is dropped
// when that resource is created, updated or deleted.
import { LABELS, RELATED_API } from "./fieldSchema.js";
import { labelFor } from "./fieldValues.js";

const entries = new Map();
const listeners = new Set();

function notify() {
  for (const listener of Array.from(listeners)) {
    listener();
  }
}

function normalizeCollection(payload) {
  if (Array.isArray(payload)) {
    return payload;
  }
  if (payload && Array.isArray(payload.results)) {
    return payload.results;
  }
  return [];
}

export function subscribeRelations(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function relationState(resource) {
  return entries.get(resource) || { status: "idle", options: [], error: "" };
}

export function loadRelations(resource) {
  const current = relationState(resource);
  if (current.status === "loading" || current.status === "ready") {
    return;
  }
  const loader = RELATED_API[resource];
  if (typeof loader !== "function") {
    entries.set(resource, {
      status: "error",
      options: [],
      error: `No API helper is available for ${resource}.`,
    });
    notify();
    return;
  }
  entries.set(resource, { status: "loading", options: [], error: "" });
  notify();
  Promise.resolve(loader())
    .then((payload) => {
      const options = normalizeCollection(payload).map((record) => ({
        id: record.id,
        key: String(record.id),
        label: labelFor(LABELS[resource] || [], record),
      }));
      entries.set(resource, { status: "ready", options, error: "" });
      notify();
    })
    .catch((loadError) => {
      entries.set(resource, {
        status: "error",
        options: [],
        error: loadError.message || `Could not load ${resource} options.`,
      });
      notify();
    });
}

export function retryRelations(resource) {
  entries.delete(resource);
  notify();
  loadRelations(resource);
}

export function invalidateRelations(resource) {
  if (!resource || !entries.has(resource)) {
    return;
  }
  entries.delete(resource);
  notify();
}
'''


FIELDS_CONTROL_SOURCE = '''// One control renderer per field type, shared by generated forms and inline
// editors. Nothing here is domain specific: the metadata comes from
// fieldSchema.js, which the generator derives from the contract.
import { useEffect, useState } from "react";

import { displayValue, isBlank } from "./fieldValues.js";
import { RESOURCE_LABELS } from "./fieldSchema.js";
import {
  loadRelations,
  relationState,
  retryRelations,
  subscribeRelations,
} from "./relationStore.js";

function resourceLabel(resource) {
  return RESOURCE_LABELS[resource] || resource.replace(/_/g, " ");
}

export function useRelationOptions(resource) {
  const [snapshot, setSnapshot] = useState(() => relationState(resource));
  useEffect(() => {
    const sync = () => setSnapshot(relationState(resource));
    const unsubscribe = subscribeRelations(sync);
    sync();
    return unsubscribe;
  }, [resource]);
  useEffect(() => {
    if (snapshot.status === "idle") {
      loadRelations(resource);
    }
  }, [resource, snapshot.status]);
  return snapshot;
}

function RelationHint({ resource, state }) {
  if (state.status === "loading" || state.status === "idle") {
    return <p className="field__hint">Loading {resourceLabel(resource)}…</p>;
  }
  if (state.status === "error") {
    return (
      <p className="field__hint field__hint--error">
        {state.error}{" "}
        <button type="button" className="button button--small" onClick={() => retryRelations(resource)}>
          Retry
        </button>
      </p>
    );
  }
  if (!state.options.length) {
    return <p className="field__hint">No {resourceLabel(resource)} records yet — add one first.</p>;
  }
  return null;
}

function RelationSelect({ field, value, onChange, inputId, error, describedBy }) {
  const state = useRelationOptions(field.relatedTo);
  const options = state.options;
  const selected = isBlank(value) ? "" : String(value);
  const missing = selected !== "" && !options.some((option) => option.key === selected);
  const loading = state.status === "loading" || state.status === "idle";
  return (
    <>
      <select
        id={inputId}
        value={selected}
        disabled={loading}
        aria-invalid={error ? "true" : undefined}
        aria-describedby={describedBy}
        onChange={(event) => {
          const chosen = options.find((option) => option.key === event.target.value);
          onChange(chosen ? chosen.id : "");
        }}
      >
        <option value="">{field.required ? `Select ${field.label.toLowerCase()}…` : "None"}</option>
        {missing ? <option value={selected}>{`#${selected}`}</option> : null}
        {options.map((option) => (
          <option key={option.key} value={option.key}>
            {option.label}
          </option>
        ))}
      </select>
      <RelationHint resource={field.relatedTo} state={state} />
    </>
  );
}

function RelationChecklist({ field, value, onChange, labelId, error, describedBy }) {
  const state = useRelationOptions(field.relatedTo);
  const options = state.options;
  const selectedIds = Array.isArray(value) ? value : [];
  const selectedKeys = selectedIds.map((id) => String(id));
  const unknown = selectedKeys.filter((key) => !options.some((option) => option.key === key));
  return (
    <>
      <div
        className="field__options"
        role="group"
        aria-labelledby={labelId}
        aria-invalid={error ? "true" : undefined}
        aria-describedby={describedBy}
      >
        {options.map((option) => (
          <label key={option.key} className="field__option">
            <input
              type="checkbox"
              value={option.key}
              checked={selectedKeys.includes(option.key)}
              onChange={(event) =>
                onChange(
                  event.target.checked
                    ? [
                        ...selectedIds.filter((id) => String(id) !== option.key),
                        option.id,
                      ]
                    : selectedIds.filter((id) => String(id) !== option.key)
                )
              }
            />
            <span>{option.label}</span>
          </label>
        ))}
      </div>
      {unknown.length ? (
        <p className="field__hint">Currently linked: {unknown.map((key) => `#${key}`).join(", ")}</p>
      ) : null}
      <RelationHint resource={field.relatedTo} state={state} />
    </>
  );
}

export function FieldControl({ field, value, onValue, error, idPrefix = "field" }) {
  const inputId = `${idPrefix}-${field.name}`;
  const labelId = `${inputId}-label`;
  const errorId = `${inputId}-error`;
  const describedBy = error ? errorId : undefined;
  const common = {
    id: inputId,
    "aria-invalid": error ? "true" : undefined,
    "aria-describedby": describedBy,
  };
  let control;
  if (field.relation === "fk") {
    control = (
      <RelationSelect
        field={field}
        value={value}
        onChange={onValue}
        inputId={inputId}
        error={error}
        describedBy={describedBy}
      />
    );
  } else if (field.relation === "m2m") {
    control = (
      <RelationChecklist
        field={field}
        value={value}
        onChange={onValue}
        labelId={labelId}
        error={error}
        describedBy={describedBy}
      />
    );
  } else if (field.type === "bool") {
    control = (
      <input
        {...common}
        type="checkbox"
        checked={value === true}
        onChange={(event) => onValue(event.target.checked)}
      />
    );
  } else if (field.choices && field.choices.length) {
    control = (
      <select {...common} value={isBlank(value) ? "" : String(value)} onChange={(event) => onValue(event.target.value)}>
        {field.required ? null : <option value="">—</option>}
        {field.choices.map((choice) => (
          <option key={choice} value={String(choice)}>
            {choice}
          </option>
        ))}
      </select>
    );
  } else if (field.type === "text") {
    control = (
      <textarea {...common} rows={3} value={value ?? ""} onChange={(event) => onValue(event.target.value)} />
    );
  } else if (field.type === "date") {
    control = (
      <input {...common} type="date" value={value ?? ""} onChange={(event) => onValue(event.target.value)} />
    );
  } else if (field.type === "datetime") {
    control = (
      <input
        {...common}
        type="datetime-local"
        step="60"
        value={value ?? ""}
        onChange={(event) => onValue(event.target.value)}
      />
    );
  } else if (field.type === "int") {
    control = (
      <input
        {...common}
        type="number"
        step="1"
        value={value ?? ""}
        onChange={(event) => onValue(event.target.value)}
      />
    );
  } else if (field.type === "float" || field.type === "decimal") {
    control = (
      <input
        {...common}
        type="number"
        step="any"
        value={value ?? ""}
        onChange={(event) => onValue(event.target.value)}
      />
    );
  } else {
    control = (
      <input {...common} type="text" value={value ?? ""} onChange={(event) => onValue(event.target.value)} />
    );
  }

  const inline = field.type === "bool" && field.relation === "";
  const labelText = field.required && field.relation !== "m2m" ? `${field.label} *` : field.label;
  const label = field.relation === "m2m" ? (
    <span className="field__label" id={labelId}>
      {labelText}
    </span>
  ) : (
    <label htmlFor={inputId}>{labelText}</label>
  );
  return (
    <div className={`field${inline ? " field--inline" : ""}`}>
      {label}
      {control}
      {error ? (
        <p className="field__error" id={errorId} role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export function FieldValue({ field, value }) {
  if (field.relation) {
    return <RelationValue field={field} value={value} />;
  }
  return <span>{displayValue(field, value)}</span>;
}

export function RelationValue({ field, value }) {
  const state = useRelationOptions(field.relatedTo);
  const label = (id) => {
    const found = state.options.find((option) => option.key === String(id));
    return found ? found.label : `#${id}`;
  };
  if (field.relation === "m2m") {
    const ids = Array.isArray(value) ? value : [];
    return <span>{ids.length ? ids.map(label).join(", ") : "—"}</span>;
  }
  if (isBlank(value)) {
    return <span>—</span>;
  }
  return <span>{label(value)}</span>;
}
'''
