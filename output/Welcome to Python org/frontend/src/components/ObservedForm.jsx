import { useState } from "react";

// The form's controls are the observed ones. Submission was never exercised during
// inspection, so nothing is sent and nothing is invented: the panel says what was
// observed and stops.
export default function ObservedForm({ form }) {
  const [submitted, setSubmitted] = useState(false);

  return (
    <form
      className="observed-form"
      data-form-method={form.method}
      data-form-action={form.action}
      onSubmit={(event) => {
        event.preventDefault();
        setSubmitted(true);
      }}
    >
      {form.controls.map((control, index) => (
        <label className="field" key={form.id + "-control-" + index}>
          <span className="field__label">
            {control.label || control.name || control.type || "control"}
            {control.required ? <span className="field__required"> (required)</span> : null}
          </span>
          {control.tag === "textarea" ? (
            <textarea name={control.name} rows={3} />
          ) : control.options && control.options.length > 0 ? (
            <select name={control.name} defaultValue={control.options[0]}>
              {control.options.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          ) : (
            <input
              type={control.type === "password" ? "password" : control.type === "email" ? "email" : control.type === "number" ? "number" : "text"}
              name={control.name}
              required={control.required}
            />
          )}
        </label>
      ))}
      <button type="submit" className="button">
        {form.submitLabel || "Submit"}
      </button>
      <p className="form-note">
        {submitted
          ? "Submission behaviour was not observed during inspection, so this form does not send data."
          : "This form was observed on " + form.pageRoute + "; its submission behaviour is unknown."}
      </p>
    </form>
  );
}
