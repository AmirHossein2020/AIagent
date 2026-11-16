import { useCallback, useEffect, useState } from "react";

import {
  mergeRecord,
  recordId,
  removeRecord,
  requireRecordId,
  sameRecord,
} from "./recordIdentity.js";
import { invalidateRelations } from "./relationStore.js";
import { ensureResourceStatus, setResourceStatus } from "./resourceStatus.js";

function normalizeCollection(payload) {
  if (Array.isArray(payload)) {
    return payload;
  }
  if (payload && Array.isArray(payload.results)) {
    return payload.results;
  }
  return [];
}

// PATCH payload for a record used as a whole (never sends the id itself).
function submittedValues(recordOrChanges) {
  if (!recordOrChanges || typeof recordOrChanges !== "object") {
    return {};
  }
  const { id, created_at, ...values } = recordOrChanges;
  return values;
}

export function useResources(api) {
  const resourceNames = Object.keys(api);
  const resourceKey = resourceNames.join("|");
  const [items, setItems] = useState(() => {
    // The list must show a loading state from the first paint, not a false
    // empty state, so the status registry is primed before the request starts.
    ensureResourceStatus(resourceNames);
    return Object.fromEntries(resourceNames.map((name) => [name, []]));
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    for (const name of resourceNames) {
      setResourceStatus(name, "loading");
    }
    // One request per resource: a failing collection does not block the others,
    // and each one reports its own status to the list that renders it.
    Promise.all(
      resourceNames.map((name) =>
        Promise.resolve(api[name].list())
          .then((payload) => {
            if (alive) {
              setItems((current) => ({ ...current, [name]: normalizeCollection(payload) }));
              setResourceStatus(name, "ready");
            }
          })
          .catch((loadError) => {
            if (alive) {
              // The list that renders this resource shows its own status, so a
              // failing collection never produces the same message twice.
              setResourceStatus(
                name,
                "error",
                loadError.message || "Could not load records from the API."
              );
            }
          })
      )
    ).finally(() => {
      if (alive) {
        setLoading(false);
      }
    });
    return () => {
      alive = false;
    };
  }, [api, resourceKey]);

  // The API owns the order; after a mutation the list is replaced with the
  // server's collection so the UI and the backend cannot disagree.
  const refresh = useCallback(
    async (resource) => {
      try {
        const payload = await api[resource].list();
        setItems((current) => ({ ...current, [resource]: normalizeCollection(payload) }));
        setResourceStatus(resource, "ready");
        return normalizeCollection(payload);
      } catch (refreshError) {
        // The mutation already succeeded; a failed re-list only leaves the
        // locally reconciled order in place.
        return null;
      }
    },
    [api]
  );

  const create = useCallback(
    async (resource, payload) => {
      try {
        const created = await api[resource].create(payload);
        if (recordId(created) !== null) {
          setItems((current) => {
            const list = current[resource] || [];
            const next = list.some((entry) => sameRecord(entry, created))
              ? mergeRecord(list, created)
              : [created, ...list];
            return { ...current, [resource]: next };
          });
        }
        invalidateRelations(resource);
        await refresh(resource);
        setError("");
        return created;
      } catch (createError) {
        throw createError;
      }
    },
    [api, refresh]
  );

  const update = useCallback(
    async (resource, recordOrId, changes) => {
      try {
        const id = requireRecordId(recordOrId, "Update");
        const submitted =
          changes && typeof changes === "object" ? changes : submittedValues(recordOrId);
        const saved = await api[resource].update(id, submitted);
        const reconciled = recordId(saved) !== null ? saved : { ...recordOrId, ...submitted, id };
        setItems((current) => ({
          ...current,
          [resource]: mergeRecord(current[resource] || [], reconciled),
        }));
        invalidateRelations(resource);
        await refresh(resource);
        setError("");
        return reconciled;
      } catch (updateError) {
        throw updateError;
      }
    },
    [api, refresh]
  );

  const remove = useCallback(
    async (resource, recordOrId) => {
      try {
        const id = requireRecordId(recordOrId, "Delete");
        await api[resource].remove(id);
        setItems((current) => ({
          ...current,
          [resource]: removeRecord(current[resource] || [], id),
        }));
        invalidateRelations(resource);
        await refresh(resource);
        setError("");
        return id;
      } catch (deleteError) {
        throw deleteError;
      }
    },
    [api, refresh]
  );

  return { items, error, loading, reload: refresh, create, update, remove };
}
