// One control renderer per field type, shared by generated forms and inline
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
