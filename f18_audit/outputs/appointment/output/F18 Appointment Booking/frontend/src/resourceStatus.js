// Per-resource load status, so a list never shows "no records yet" while the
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
