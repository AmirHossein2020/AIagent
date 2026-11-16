"""Deterministic frontend runtime: record identity, CRUD controller and App shell.

Every generated React application imports the same three pieces, so record
identity and state reconciliation cannot drift between an LLM-authored
`App.jsx` and the generated pages:

* `recordIdentity.js` — pure id/reconciliation helpers (no React).
* `crud.js` — `useResources(api)`, the only owner of record state and API calls.
* `App.jsx` — wiring of the generated pages to that controller.

The generated item components call `onUpdate(record, changes)` and
`onDelete(record)`; the controller resolves the canonical id itself.
"""

from core.domain import plural_name
from core.project_contract import api_names


RECORD_IDENTITY_SOURCE = '''// One definition of record identity for the whole generated frontend.
//
// A record is any object carrying an `id`; an id is a number or a non-empty
// string. Everything that compares, replaces or removes records goes through
// these helpers, so a record is never compared with a bare id.

export function recordId(value) {
  if (value === null || value === undefined) {
    return null;
  }
  if (typeof value === "object") {
    return recordId(value.id);
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }
  if (typeof value !== "string") {
    return null;
  }
  const text = value.trim();
  return text === "" ? null : text;
}

export function sameRecord(left, right) {
  const a = recordId(left);
  const b = recordId(right);
  return a !== null && b !== null && String(a) === String(b);
}

export function requireRecordId(target, action) {
  const id = recordId(target);
  if (id === null) {
    throw new Error(`${action} needs a saved record.`);
  }
  return id;
}

export function mergeRecord(list, updated) {
  if (!Array.isArray(list) || recordId(updated) === null) {
    return list;
  }
  return list.map((entry) =>
    sameRecord(entry, updated) ? { ...entry, ...updated, id: entry.id } : entry
  );
}

export function removeRecord(list, target) {
  if (!Array.isArray(list) || recordId(target) === null) {
    return list;
  }
  return list.filter((entry) => !sameRecord(entry, target));
}
'''


CRUD_SOURCE = '''import { useCallback, useEffect, useState } from "react";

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
'''


def record_identity_source():
    return RECORD_IDENTITY_SOURCE


def crud_source():
    return CRUD_SOURCE


def app_source(contract):
    """The canonical application shell: one page at a time behind a tab row.

    This is the only shell implementation in the project. Both the deterministic
    generator and the model-driven path use it: a real-LLM run is not allowed to
    invent its own shell (see ``agents/frontend_shell.py`` for the contract and
    the static checker). The model's frontend contribution is the page copy in
    ``src/appConfig.js`` — labels and subtitle — which this shell reads with a
    generated fallback for every value.
    """
    api_imports = []
    resource_map = []
    page_blocks = []
    tabs = []
    for resource in contract.resources:
        names = api_names(resource.name)
        api_imports.append(
            "  {list},\n  {create},\n  {update},\n  {delete},".format(**names)
        )
        resource_map.append(
            '  {name}: {{ list: {list}, create: {create}, update: {update}, remove: {delete} }},'.format(
                name=resource.name, **names
            )
        )
        bool_field = next(
            (field for field in resource.fields if field.type == "bool" and not field.relation),
            None,
        )
        toggle = (
            '            onToggle={(record) => update("'
            + resource.name
            + '", record, { '
            + bool_field.name
            + ": !record."
            + bool_field.name
            + " })}"
            if bool_field
            else ""
        )
        page_blocks.append(
            '        {active === "'
            + resource.name
            + '" ? (\n'
            + "          <"
            + resource.page_name
            + "\n"
            + "            items={items."
            + resource.name
            + "}\n"
            + '            onCreate={(payload) => create("'
            + resource.name
            + '", payload)}\n'
            + '            onUpdate={(record, changes) => update("'
            + resource.name
            + '", record, changes)}\n'
            + '            onDelete={(record) => remove("'
            + resource.name
            + '", record)}'
            + ("\n" + toggle if toggle else "")
            + "\n"
            + "          />\n"
            + "        ) : null}"
        )
        tab_label = plural_name(resource.model).capitalize()
        tabs.append(
            "          <button\n"
            + '            key="'
            + resource.name
            + '"\n'
            + '            type="button"\n'
            + '            className={`tab ${active === "'
            + resource.name
            + '" ? "tab--active" : ""}`}\n'
            + '            aria-current={active === "'
            + resource.name
            + '" ? "page" : undefined}\n'
            + '            onClick={() => setActive("'
            + resource.name
            + '")}\n'
            + "          >\n            "
            + '{PAGE_LABELS["'
            + resource.name
            + '"] ?? "'
            + tab_label
            + '"}\n'
            + "          </button>"
        )
    page_imports = "\n".join(
        'import {page} from "./pages/{page}.jsx";'.format(page=resource.page_name)
        for resource in contract.resources
    )
    described = ", ".join(resource.name.replace("_", " ") for resource in contract.resources)
    first = contract.resources[0]
    return (
        'import { useState } from "react";\n\n'
        'import "./App.css";\n'
        'import { APP_SUBTITLE, PAGE_LABELS } from "./appConfig.js";\n'
        'import { useResources } from "./crud.js";\n'
        "import {\n"
        + "\n".join(api_imports)
        + '\n} from "./api.js";\n'
        + page_imports
        + "\n\n"
        "// The generated CRUD controller owns record state, record identity and every\n"
        "// API call. App.jsx only wires the generated pages to that controller, so an\n"
        "// edit or delete updates the list from the server response immediately.\n"
        "// The page labels and subtitle come from ./appConfig.js, so application copy\n"
        "// can change without a second shell implementation.\n"
        "const resources = {\n"
        + "\n".join(resource_map)
        + "\n};\n\n"
        "export default function App() {\n"
        '  const [active, setActive] = useState("' + first.name + '");\n'
        "  const { items, error, create, update, remove } = useResources(resources);\n\n"
        "  return (\n"
        '    <main className="app">\n'
        '      <header className="app__header">\n'
        "        <h1>" + contract.project_name + "</h1>\n"
        '        <p className="app__subtitle">\n'
        '          {APP_SUBTITLE || "Manage ' + described + ' in one place."}\n'
        "        </p>\n"
        '        <nav className="tabs" aria-label="Sections">\n'
        + "\n".join(tabs)
        + "\n        </nav>\n"
        "      </header>\n"
        "      {error ? (\n"
        '        <p className="form-error" role="alert">\n'
        "          {error}\n"
        "        </p>\n"
        "      ) : null}\n"
        + "\n".join(page_blocks)
        + "\n    </main>\n"
        "  );\n"
        "}\n"
    )
