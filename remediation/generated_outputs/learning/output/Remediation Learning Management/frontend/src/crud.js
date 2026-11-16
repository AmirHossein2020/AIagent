import { useCallback, useEffect, useState } from "react";

import {
  mergeRecord,
  recordId,
  removeRecord,
  requireRecordId,
  sameRecord,
} from "./recordIdentity.js";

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
  const [items, setItems] = useState(() =>
    Object.fromEntries(resourceNames.map((name) => [name, []]))
  );
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    Promise.all(
      resourceNames.map((name) =>
        Promise.resolve(api[name].list()).then((payload) => [name, normalizeCollection(payload)])
      )
    )
      .then((entries) => {
        if (alive) {
          setItems(Object.fromEntries(entries));
          setError("");
        }
      })
      .catch((loadError) => {
        if (alive) {
          setError(loadError.message || "Could not load records from the API.");
        }
      })
      .finally(() => {
        if (alive) {
          setLoading(false);
        }
      });
    return () => {
      alive = false;
    };
  }, [api, resourceKey]);

  const create = useCallback(
    async (resource, payload) => {
      try {
        const created = await api[resource].create(payload);
        if (recordId(created) !== null) {
          setItems((current) => {
            const list = current[resource] || [];
            const next = list.some((entry) => sameRecord(entry, created))
              ? mergeRecord(list, created)
              : [...list, created];
            return { ...current, [resource]: next };
          });
        }
        setError("");
        return created;
      } catch (createError) {
        setError(createError.message || "Could not create the record.");
        throw createError;
      }
    },
    [api]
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
        setError("");
        return reconciled;
      } catch (updateError) {
        setError(updateError.message || "Could not update the record.");
        throw updateError;
      }
    },
    [api]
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
        setError("");
        return id;
      } catch (deleteError) {
        setError(deleteError.message || "Could not delete the record.");
        throw deleteError;
      }
    },
    [api]
  );

  return { items, error, loading, create, update, remove };
}
