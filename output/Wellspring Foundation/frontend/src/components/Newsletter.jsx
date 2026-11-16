import { useState } from "react";
import { SITE } from "../site.js";

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export default function Newsletter({ section }) {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState("idle");
  const [message, setMessage] = useState("");

  function submit(event) {
    event.preventDefault();
    if (!EMAIL.test(email.trim())) {
      setStatus("error");
      setMessage("Enter an email address we can actually reach.");
      return;
    }
    setStatus("done");
    setMessage("You are on the list for this demonstration site. Nothing was sent to a server.");
  }

  return (
    <section className="section section--newsletter" data-section-kind="newsletter">
      <div className="newsletter">
        <div className="newsletter__copy">
          <h2 className="section__title">{section.title}</h2>
          <p className="section__intro">{section.body}</p>
        </div>
        <form className="newsletter__form" noValidate onSubmit={submit} data-newsletter-form="true">
          <label className="field">
            <span className="field__label">{section.label}</span>
            <input
              type="email"
              value={email}
              data-newsletter-email="true"
              aria-invalid={status === "error" ? "true" : undefined}
              onChange={(event) => {
                setEmail(event.target.value);
                setStatus("idle");
                setMessage("");
              }}
            />
          </label>
          <button type="submit" className="button" data-newsletter-submit="true">{section.cta}</button>
          {message ? (
            <p
              className={status === "error" ? "field__error" : "form-success"}
              role={status === "error" ? "alert" : "status"}
              data-newsletter-status={status}
            >
              {message}
            </p>
          ) : null}
          <p className="form-note">{section.note}</p>
          <p className="disclaimer">{SITE.disclaimers.form}</p>
        </form>
      </div>
    </section>
  );
}
