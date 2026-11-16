import { useRef, useState } from "react";

import { FIELDS } from "../fieldSchema.js";
import { FieldControl, FieldValue } from "../fields.jsx";
import {
  errorsFrom,
  fromRecord,
  toPayload,
  validateValues,
} from "../fieldValues.js";

const fields = FIELDS.menu_item;
const titleField = fields[0];
const otherFields = fields.filter((field) => field !== titleField);

export default function MenuItemItem({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [values, setValues] = useState(() => fromRecord(fields, item));
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const acting = useRef(false);

  async function run(action) {
    if (acting.current) {
      return;
    }
    acting.current = true;
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (actionError) {
      const fieldErrors = errorsFrom(actionError);
      setErrors(fieldErrors);
      setError(
        Object.keys(fieldErrors).length
          ? ""
          : actionError.message || "The action failed."
      );
    } finally {
      acting.current = false;
      setBusy(false);
    }
  }

  function update(name, value) {
    setValues((current) => ({ ...current, [name]: value }));
    setErrors((current) => {
      if (!current[name]) {
        return current;
      }
      const next = { ...current };
      delete next[name];
      return next;
    });
  }

  function startEdit() {
    setValues(fromRecord(fields, item));
    setErrors({});
    setError("");
    setEditing(true);
  }

  async function handleSave(event) {
    event.preventDefault();
    const found = validateValues(fields, values);
    setErrors(found);
    setError("");
    if (Object.keys(found).length > 0) {
      return;
    }
    await run(async () => {
      await onUpdate(item, toPayload(fields, values));
      setEditing(false);
    });
  }

  return (
    <li className="item">
      {editing ? (
        <form className="item__edit" onSubmit={handleSave}>
          {fields.map((field) => (
            <FieldControl
              key={field.name}
              field={field}
              value={values[field.name]}
              onValue={(next) => update(field.name, next)}
              error={errors[field.name]}
              idPrefix={"menu_item-" + item.id}
            />
          ))}
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>
              Save
            </button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <label className="item__check">
            <input
              type="checkbox"
              checked={Boolean(item.available)}
              disabled={busy}
              onChange={() => run(() => onToggle(item))}
              aria-label={"Toggle available for " + item.name}
            />
          </label>
          <div className="item__text">
            <p className="item__title">
              {titleField.relation || titleField.type !== "str" ? `${titleField.label}: ` : null}
              <FieldValue field={titleField} value={item[titleField.name]} />
            </p>
            {otherFields.map((field) => (
              <p className="item__description" key={field.name}>
                {field.label}: <FieldValue field={field} value={item[field.name]} />
              </p>
            ))}
          </div>
          <div className="item__actions">
            <button type="button" className="button" onClick={startEdit} disabled={busy}>
              Edit
            </button>
            <button
              type="button"
              className="button button--danger"
              onClick={() => run(() => onDelete(item))}
              disabled={busy}
            >
              Delete
            </button>
          </div>
        </div>
      )}
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </li>
  );
}
