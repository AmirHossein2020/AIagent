import { useState } from "react";
import { SITE } from "../site.js";

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export default function ContactForm({ section }) {
  const [values, setValues] = useState({ subject: section.subjects[0] || "" });
  const [errors, setErrors] = useState({});
  const [sent, setSent] = useState(false);

  function update(name, value) {
    setValues((current) => ({ ...current, [name]: value }));
    setErrors((current) => ({ ...current, [name]: "" }));
    setSent(false);
  }

  function validate() {
    const found = {};
    for (const field of section.fields) {
      const value = String(values[field.name] || "").trim();
      if (field.required && !value) {
        found[field.name] = field.label + " is required.";
      } else if (field.type === "email" && value && !EMAIL.test(value)) {
        found[field.name] = "That does not look like an email address.";
      } else if (field.min_length && value.length < field.min_length) {
        found[field.name] = field.label + " needs at least " + field.min_length + " characters.";
      }
    }
    return found;
  }

  function submit(event) {
    event.preventDefault();
    const found = validate();
    setErrors(found);
    setSent(Object.keys(found).length === 0);
  }

  return (
    <section className="section section--contact" data-section-kind="contact">
      <header className="section__header">
        <h2 className="section__title">{section.title}</h2>
        <p className="section__intro">{section.body}</p>
      </header>
      <form className="contact-form" noValidate onSubmit={submit} data-contact-form="true">
        {section.subjects && section.subjects.length ? (
          <label className="field">
            <span className="field__label">What is this about?</span>
            <select
              name="subject"
              value={values.subject || ""}
              data-contact-subject="true"
              onChange={(event) => update("subject", event.target.value)}
            >
              {section.subjects.map((subject) => (
                <option key={subject} value={subject}>{subject}</option>
              ))}
            </select>
          </label>
        ) : null}
        {section.fields.map((field) => (
          <label className="field" key={field.name}>
            <span className="field__label">
              {field.label}
              {field.required ? <span className="field__required"> (required)</span> : null}
            </span>
            {field.type === "textarea" ? (
              <textarea
                name={field.name}
                rows={5}
                value={values[field.name] || ""}
                aria-invalid={errors[field.name] ? "true" : undefined}
                data-contact-field={field.name}
                onChange={(event) => update(field.name, event.target.value)}
              />
            ) : (
              <input
                type={field.type === "email" ? "email" : "text"}
                name={field.name}
                value={values[field.name] || ""}
                aria-invalid={errors[field.name] ? "true" : undefined}
                data-contact-field={field.name}
                onChange={(event) => update(field.name, event.target.value)}
              />
            )}
            {errors[field.name] ? (
              <span className="field__error" role="alert" data-field-error={field.name}>
                {errors[field.name]}
              </span>
            ) : null}
          </label>
        ))}
        <button type="submit" className="button" data-contact-submit="true">{section.submit_label}</button>
        <p className="form-note">{section.note}</p>
        {sent ? (
          <p className="form-success" role="status" data-form-status="sent">
            Thank you — your message is ready for {section.brand}. Nothing was sent anywhere: this demonstration site keeps
            the message in the page.
          </p>
        ) : null}
      </form>
      <p className="disclaimer">{SITE.disclaimers.form}</p>
    </section>
  );
}
