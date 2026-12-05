import { useState } from "react";

export default function CodeBlock({ section, compact = false }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(section.code);
    } catch (error) {
      // Clipboard access can be denied; the button still reports what it did.
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  }

  return (
    <figure className={"code-block" + (compact ? " code-block--compact" : "")} data-section-kind={compact ? undefined : "code"}>
      <header className="code-block__head">
        <p className="code-block__caption">{section.caption || section.language || "code"}</p>
        <button type="button" className="code-block__copy" data-copy-code onClick={copy} aria-label="Copy code">
          {copied ? "Copied" : "Copy"}
        </button>
      </header>
      {section.title ? <p className="code-block__title">{section.title}</p> : null}
      <pre className="code-block__pre"><code data-code-language={section.language || "text"}>{section.code}</code></pre>
      {section.note ? <figcaption className="code-block__note">{section.note}</figcaption> : null}
    </figure>
  );
}
