import { useRef, useState } from "react";

import { FIELDS } from "../fieldSchema.js";
import { FieldControl } from "../fields.jsx";
import {
  errorsFrom,
  initialValues,
  toPayload,
  validateValues,
} from "../fieldValues.js";

const fields = FIELDS.stock_movement;

export default function StockMovementForm({ onCreate }) {
  const [values, setValues] = useState(() => initialValues(fields));
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  // A synchronous lock: state updates are asynchronous, so a second click can
  // otherwise start a second POST before `saving` renders.
  const submitting = useRef(false);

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

  async function handleSubmit(event) {
    event.preventDefault();
    if (submitting.current) {
      return;
    }
    const found = validateValues(fields, values);
    setErrors(found);
    setError("");
    if (Object.keys(found).length > 0) {
      return;
    }
    submitting.current = true;
    setSaving(true);
    try {
      await onCreate(toPayload(fields, values));
      // Reset every field, relations included, so the next record never
      // inherits the previous record's links.
      setValues(initialValues(fields));
      setErrors({});
    } catch (submitError) {
      const fieldErrors = errorsFrom(submitError);
      setErrors(fieldErrors);
      setError(
        Object.keys(fieldErrors).length
          ? ""
          : submitError.message || "Could not save the record."
      );
    } finally {
      submitting.current = false;
      setSaving(false);
    }
  }

  return (
    <form className="item-form" onSubmit={handleSubmit}>
      <div className="item-form__fields">
        {fields.map((field) => (
          <FieldControl
            key={field.name}
            field={field}
            value={values[field.name]}
            onValue={(next) => update(field.name, next)}
            error={errors[field.name]}
            idPrefix="stock_movement-new"
          />
        ))}
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
