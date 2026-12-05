"""React/Vite/TypeScript frontend emission.

Every page is generated from the resource that approved it: a create form only
when ``create`` was approved, an edit form only when ``update`` was approved, a
button per *declared* transition, and no button at all for an operation the
contract does not contain. Data is fetched through ``src/api/client.ts`` and
nowhere else, so the frontend can never show a success the backend did not
return.
"""

from fullstack.generation import api


def _pascal(value):
    parts = [part for part in str(value).replace("-", "_").split("_") if part]
    return "".join(part[:1].upper() + part[1:] for part in parts) or "Item"


def _page_name(resource):
    return _pascal(resource.name) + "Page"


def _default_value(field):
    if field.type in ("int", "float", "decimal"):
        return "0"
    if field.type == "bool":
        return "false"
    return '""'


def _input_type(field_type):
    if field_type in ("int", "float", "decimal"):
        return "number"
    if field_type == "date":
        return "date"
    if field_type == "datetime":
        return "datetime-local"
    return "text"


def _ts_cast(field_type):
    if field_type in ("int", "float", "decimal"):
        return "number"
    if field_type == "bool":
        return "boolean"
    return "string"


def _page_source(generation_input, resource):
    model = api.model_name(resource)
    input_model = api.input_model_name(resource)
    page = _page_name(resource)
    writable = api.input_fields(resource)
    relations = api.relation_fields(resource)
    create = f"{resource.name}.create" in resource.operations
    update = f"{resource.name}.update" in resource.operations
    form_present = bool(create or update)
    transition_workflows = [
        workflow for workflow in generation_input.workflows if workflow.resource == resource.name
    ]
    transitions = [
        (workflow, transition) for workflow in transition_workflows for transition in workflow.transitions
    ]

    lines = [
        'import { useEffect, useState } from "react";',
        "",
        "import {",
        "  ApiError,",
    ]
    if create:
        lines.append(f"  create{model},")
    lines.append(f"  list{model},")
    if update:
        lines.append(f"  update{model},")
    for _, transition in transitions:
        lines.append(f"  transition{model}{_pascal(transition.name)},")
    lines.append(f"  type {model},")
    if form_present:
        lines.append(f"  type {input_model},")
    lines.append('} from "../api/client";')
    lines.append("")

    if form_present:
        lines.append(f"const empty: {input_model} = {{")
        for field in writable:
            lines.append(f"  {field.name}: {_default_value(field)},")
        for relation in relations:
            lines.append(f"  {relation.name}_id: 0,")
        lines += ["};", ""]

    lines += [
        f"export function {page}() {{",
        f"  const [rows, setRows] = useState<{model}[]>([]);",
        "  const [loading, setLoading] = useState(true);",
        "  const [error, setError] = useState<string | null>(null);",
        "  const [notice, setNotice] = useState<string | null>(null);",
    ]
    if form_present:
        lines += [
            f"  const [form, setForm] = useState<{input_model}>(empty);",
            "  const [editing, setEditing] = useState<number | null>(null);",
        ]
    lines += [
        "",
        "  async function refresh() {",
        "    setLoading(true);",
        "    setError(null);",
        "    try {",
        f"      const data = await list{model}(1, 25);",
        "      setRows(data.results);",
        "    } catch (problem) {",
        '      setError(problem instanceof ApiError ? problem.message : "The list could not be loaded.");',
        "    } finally {",
        "      setLoading(false);",
        "    }",
        "  }",
        "",
        "  useEffect(() => {",
        "    void refresh();",
        "  }, []);",
        "",
    ]
    if form_present:
        lines += [
            "  async function submit(event: React.FormEvent) {",
            "    event.preventDefault();",
            "    setError(null);",
            "    setNotice(null);",
            "    try {",
        ]
        if create:
            lines += [
                "      if (editing === null) {",
                f"        await create{model}(form);",
                '        setNotice("Saved.");',
                "      } else {",
            ]
        if update:
            lines += [
                f"        await update{model}(editing, form);",
                '        setNotice("Updated.");',
            ]
        if create:
            lines.append("      }")
        lines += [
            "      setForm(empty);",
            "      setEditing(null);",
            "      await refresh();",
            "    } catch (problem) {",
            '      setError(problem instanceof ApiError ? problem.message : "The change was not saved.");',
            "    }",
            "  }",
            "",
        ]
    if transitions:
        lines += [
            "  async function runTransition(id: number, run: (id: number) => Promise<unknown>) {",
            "    setError(null);",
            "    setNotice(null);",
            "    try {",
            "      await run(id);",
            '      setNotice("Transition applied.");',
            "      await refresh();",
            "    } catch (problem) {",
            '      setError(problem instanceof ApiError ? problem.message : "The transition was refused.");',
            "    }",
            "  }",
            "",
        ]
    lines += [
        "  return (",
        f'    <section aria-labelledby="{resource.name}-heading" className="panel">',
        f'      <h2 id="{resource.name}-heading">{_html(resource.label)}</h2>',
        '      {error && <p role="alert" className="error">{error}</p>}',
        '      {notice && <p role="status" className="notice">{notice}</p>}',
        "      {loading ? (",
        '        <p data-testid="loading">Loading…</p>',
        "      ) : rows.length === 0 ? (",
        f'        <p data-testid="empty">No {_html(resource.label.lower())} records yet.</p>',
        "      ) : (",
        '        <ul className="rows">',
        "          {rows.map((row) => (",
        "            <li key={row.id}>",
        '              <span># {row.id}</span>',
    ]
    for field in api.visible_fields(resource)[:4]:
        lines.append("              <span>{row." + field.name + "}</span>")
    if resource.states:
        lines.append('              {row.status && <span className="badge">{row.status}</span>}')
    if update:
        lines += [
            "              <button",
            '                type="button"',
            "                onClick={() => {",
            "                  setEditing(row.id);",
            "                  setForm({",
        ]
        for field in writable:
            if field.type == "bool":
                lines.append(f"                    {field.name}: Boolean(row.{field.name}),")
            else:
                lines.append(f"                    {field.name}: row.{field.name} as {_ts_cast(field.type)},")
        for relation in relations:
            lines.append(f"                    {relation.name}_id: Number(row.{relation.name}_id ?? 0),")
        lines += [
            "                  });",
            "                }}",
            "              >",
            "                Edit",
            "              </button>",
        ]
    for _, transition in transitions:
        lines += [
            "              <button",
            '                type="button"',
            f'                onClick={{() => void runTransition(row.id, transition{model}{_pascal(transition.name)})}}',
            "              >",
            f"                {transition.name.replace('_', ' ').title()}",
            "              </button>",
        ]
    lines += [
        "            </li>",
        "          ))}",
        "        </ul>",
        "      )}",
        "",
    ]
    if form_present:
        lines += [
            '      <form onSubmit={submit} className="form">',
            '        <h3>{editing === null ? "New record" : `Edit #${editing}`}</h3>',
        ]
        for field in writable:
            label = field.name.replace("_", " ").title()
            update_expression = "Number(event.target.value)" if field.type in ("int", "float", "decimal") else "event.target.value"
            if field.type == "bool":
                lines += [
                    "        <label>",
                    f"          {label}",
                    "          <input type=\"checkbox\" checked={form." + field.name + "}",
                    "            onChange={(event) => setForm({ ...form, " + field.name + ": event.target.checked })} />",
                    "        </label>",
                ]
            elif field.type == "text":
                lines += [
                    "        <label>",
                    f"          {label}",
                    '          <textarea value={form.' + field.name + ' ?? ""}',
                    "            onChange={(event) => setForm({ ...form, " + field.name + ": event.target.value })} />",
                    "        </label>",
                ]
            else:
                step = ' step="0.01"' if field.type in ("float", "decimal") else (' step="1"' if field.type == "int" else "")
                required = " required" if field.required else ""
                value = (
                    "value={form." + field.name + " ?? 0}"
                    if field.type in ("int", "float", "decimal")
                    else 'value={form.' + field.name + ' ?? ""}'
                )
                lines += [
                    "        <label>",
                    f"          {label}",
                    f'          <input type="{_input_type(field.type)}"{step}{required} {value}',
                    "            onChange={(event) => setForm({ ...form, " + field.name + ": " + update_expression + " })} />",
                    "        </label>",
                ]
        for relation in relations:
            label = relation.name.replace("_", " ").title()
            lines += [
                "        <label>",
                f"          {label} id",
                '          <input type="number" required value={form.' + relation.name + '_id || 0}',
                "            onChange={(event) => setForm({ ...form, " + relation.name + "_id: Number(event.target.value) })} />",
                "        </label>",
            ]
        lines += [
            '        <button type="submit">{editing === null ? "Create" : "Save"}</button>',
            "      </form>",
        ]
    lines += [
        "    </section>",
        "  );",
        "}",
        "",
    ]
    return "\n".join(lines)


APP_TEMPLATE = """import { useEffect, useState } from "react";

import { ApiError, getSession, login, logout, type SessionState } from "./api/client";
@@IMPORTS@@

const PROJECT_NAME = @@PROJECT_NAME@@;

const PAGES = [
@@PAGE_ENTRIES@@
];

export function App() {
  const [session, setSession] = useState<SessionState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState(PAGES.length ? PAGES[0].key : "");

  useEffect(() => {
    getSession()
      .then(setSession)
      .catch((problem) =>
        setError(problem instanceof ApiError ? problem.message : "The session could not be loaded."),
      );
  }, []);

  async function signOut() {
    try {
      await logout();
      setSession({ authenticated: false, user: null, csrf_token: "" });
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "Sign out failed.");
    }
  }

  if (error && !session) {
    return (
      <main className="shell">
        <p role="alert" className="error">{error}</p>
      </main>
    );
  }
  if (!session) {
    return <main className="shell"><p>Loading…</p></main>;
  }
  if (!session.authenticated) {
    return <LoginPage onSignedIn={setSession} />;
  }
  const page = PAGES.find((entry) => entry.key === active) ?? PAGES[0];
  return (
    <div className="shell">
      <header className="topbar">
        <strong>{PROJECT_NAME}</strong>
        <nav>
          {PAGES.map((entry) => (
            <button
              key={entry.key}
              type="button"
              onClick={() => setActive(entry.key)}
              aria-pressed={entry.key === page.key}
            >
              {entry.label}
            </button>
          ))}
        </nav>
        <span>{session.user?.username}</span>
        <button type="button" onClick={() => void signOut()}>Sign out</button>
      </header>
      {error && <p role="alert" className="error">{error}</p>}
      {page ? page.render() : <p>No approved resource is readable for this application.</p>}
    </div>
  );
}

function LoginPage({ onSignedIn }: { onSignedIn: (session: SessionState) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onSignedIn(await login(username, password));
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <h1>{PROJECT_NAME}</h1>
      <form onSubmit={submit} className="form">
        <label>
          Username
          <input value={username} onChange={(event) => setUsername(event.target.value)} required autoComplete="username" />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            autoComplete="current-password"
          />
        </label>
        {error && <p role="alert" className="error">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      </form>
    </main>
  );
}
"""

STYLES = """body { margin: 0; font-family: system-ui, sans-serif; background: #f7f7f5; color: #1d1d1b; }
.shell { max-width: 960px; margin: 0 auto; padding: 2rem 1rem; }
.topbar { display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; margin-bottom: 1.5rem; }
.topbar nav { display: flex; gap: 0.5rem; }
.panel { background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 1rem; }
.rows { list-style: none; padding: 0; margin: 0 0 1rem; }
.rows li { display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid #eee; }
.badge { background: #eef; border-radius: 999px; padding: 0 0.5rem; font-size: 0.8rem; }
.form { display: grid; gap: 0.75rem; max-width: 420px; }
label { display: grid; gap: 0.25rem; font-size: 0.9rem; }
input, textarea, button { font: inherit; padding: 0.4rem 0.5rem; }
button { cursor: pointer; }
.error { color: #a30000; }
.notice { color: #0a5c2a; }
"""


def _html(value):
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def frontend_files(generation_input):
    resources = [
        resource for resource in generation_input.resources if f"{resource.name}.read" in resource.operations
    ]
    files = {
        "frontend/package.json": (
            "{\n"
            '  "name": "generated-frontend",\n'
            '  "private": true,\n'
            '  "version": "1.0.0",\n'
            '  "type": "module",\n'
            '  "scripts": {\n'
            '    "dev": "vite --host 127.0.0.1",\n'
            '    "build": "tsc --noEmit && vite build",\n'
            '    "preview": "vite preview --host 127.0.0.1"\n'
            "  },\n"
            '  "dependencies": {\n'
            '    "react": "^18.3.1",\n'
            '    "react-dom": "^18.3.1"\n'
            "  },\n"
            '  "devDependencies": {\n'
            '    "@types/react": "^18.3.12",\n'
            '    "@types/react-dom": "^18.3.1",\n'
            '    "@vitejs/plugin-react": "^4.3.4",\n'
            '    "typescript": "^5.6.3",\n'
            '    "vite": "^5.4.11"\n'
            "  }\n"
            "}\n"
        ),
        "frontend/tsconfig.json": (
            "{\n"
            '  "compilerOptions": {\n'
            '    "target": "ES2022",\n'
            '    "lib": ["ES2022", "DOM", "DOM.Iterable"],\n'
            '    "module": "ESNext",\n'
            '    "moduleResolution": "bundler",\n'
            '    "jsx": "react-jsx",\n'
            '    "strict": true,\n'
            '    "noEmit": true,\n'
            '    "skipLibCheck": true,\n'
            '    "types": ["vite/client"]\n'
            "  },\n"
            '  "include": ["src"]\n'
            "}\n"
        ),
        "frontend/vite.config.ts": (
            'import { defineConfig } from "vite";\n'
            'import react from "@vitejs/plugin-react";\n\n'
            "export default defineConfig({\n"
            "  plugins: [react()],\n"
            "  server: {\n"
            '    proxy: { "/api": "http://127.0.0.1:8000" },\n'
            "  },\n"
            "});\n"
        ),
        "frontend/index.html": (
            "<!doctype html>\n"
            '<html lang="en">\n'
            "  <head>\n"
            '    <meta charset="utf-8" />\n'
            '    <meta name="viewport" content="width=device-width, initial-scale=1" />\n'
            f"    <title>{_html(generation_input.project.project_name or 'Generated application')}</title>\n"
            "  </head>\n"
            "  <body>\n"
            '    <div id="root"></div>\n'
            '    <script type="module" src="/src/main.tsx"></script>\n'
            "  </body>\n"
            "</html>\n"
        ),
        "frontend/src/main.tsx": (
            'import { StrictMode } from "react";\n'
            'import { createRoot } from "react-dom/client";\n\n'
            'import { App } from "./App";\n'
            'import "./styles.css";\n\n'
            'const container = document.getElementById("root");\n'
            'if (!container) throw new Error("missing #root");\n'
            "createRoot(container).render(\n"
            "  <StrictMode>\n"
            "    <App />\n"
            "  </StrictMode>,\n"
            ");\n"
        ),
        "frontend/src/styles.css": STYLES,
        "frontend/.env.example": "VITE_API_BASE=\n",
    }

    imports = []
    entries = []
    for resource in resources:
        page = _page_name(resource)
        imports.append(f'import {{ {page} }} from "./pages/{page}";')
        entries.append(
            '  { key: "%s", label: "%s", render: () => <%s /> },'
            % (resource.name, _html(resource.label), page)
        )
        files[f"frontend/src/pages/{page}.tsx"] = _page_source(generation_input, resource)
    files["frontend/src/App.tsx"] = (
        APP_TEMPLATE.replace("@@IMPORTS@@", "\n".join(imports))
        .replace("@@PAGE_ENTRIES@@", "\n".join(entries))
        .replace("@@PROJECT_NAME@@", repr(_html(generation_input.project.project_name or "Generated application")))
    )
    return files


__all__ = ["frontend_files"]
