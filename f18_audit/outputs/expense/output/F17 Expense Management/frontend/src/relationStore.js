// Option cache for ForeignKey / ManyToMany selectors.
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
