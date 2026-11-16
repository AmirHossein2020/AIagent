"""The one frontend shell contract, shared by generation and validation.

Before F20 the shell was authored twice: the deterministic generator rendered
`App.jsx` from this contract, and a real-LLM run asked the model to write its own
`App.jsx` from a prompt that showed a single page and no tab row. Two shells
meant two behaviours, and F19 proved it in a browser: one real-LLM application
rendered a `div.app` root with untouched `nav.nav` markup, the other stacked all
four pages and kept an `active` state it never used.

The contract is therefore stated once, here, and both sides read it:

* `agents.frontend_runtime.app_source` renders it (the only implementation);
* `agents.validator.check_app_shell` detects a violation statically;
* `core.orchestrator` replaces any model-authored `App.jsx` that violates it.

Static detection is a fast guard, never proof. Only the F19 browser navigation
cases can prove that a click actually switches the rendered page.
"""

import re

SHELL_CONTRACT = """\
A generated frontend has exactly one shell, with all of:

1. a single `<main className="app">` root;
2. a `<nav className="tabs" aria-label="Sections">` row with one
   `<button type="button">` per resource;
3. one page rendered at a time, each gated by `active === "<resource>"`;
4. every tab button switching the page with `onClick={() => setActive("<resource>")}`;
5. the active tab marked with `className="tab tab--active"` and
   `aria-current="page"` (and nothing else marked current);
6. the page heading as `<h1>` inside the shared header, with the shared
   `./App.css` import and its `.tabs` / `.tab` / `.tab--active` rules;
7. request failures surfaced in a `role="alert"` element;
8. the generated pages used with their F18 props (items, onCreate, onUpdate,
   onDelete, onToggle) and the F18 field controls, loading states and CRUD
   controller left untouched.
"""

# The one frontend file a model may author in a multi-resource project: the
# application copy the canonical shell reads (with a generated fallback).
APP_CONFIG_PATH = "frontend/src/appConfig.js"
APP_SUBTITLE_EXPORT = re.compile(r"export\s+const\s+APP_SUBTITLE\s*=\s*['\"]")
PAGE_LABELS_EXPORT = re.compile(r"export\s+const\s+PAGE_LABELS\s*=\s*\{")

ROOT = re.compile(r"<main className=\"app\">")
NAV = re.compile(r"<nav className=\"tabs\"[^>]*>")
ACTIVE_TAB = re.compile(r'aria-current=\{active === "([a-z_][a-z0-9_]*)" \? "page" : undefined\}')
# The page gate, not the two inline ternaries on the tab button itself.
GATE = re.compile(r'\{active === "([a-z_][a-z0-9_]*)" \? \(')
SWITCH = re.compile(r'onClick=\{\(\) => setActive\("([a-z_][a-z0-9_]*)"\)\}')
ALERT = re.compile(r'role="alert"')
CSS_IMPORT = re.compile(r'import\s+"\./App\.css"|import\s+\'\./App\.css\'')
ACTIVE_CLASS = re.compile(r"tab--active")


def tab_state(source):
    """resource name -> dict of the shell facts observed for it."""
    gates = GATE.findall(source)
    switches = SWITCH.findall(source)
    actives = ACTIVE_TAB.findall(source)
    return {
        "gated": {name: gates.count(name) for name in set(gates)},
        "switched": {name: switches.count(name) for name in set(switches)},
        "current": {name: actives.count(name) for name in set(actives)},
    }


def canonical_shell_errors(source, contract, require_css_import=True):
    """Every way ``source`` fails the shell contract, most structural first.

    An empty list means the file *looks* canonical. It does not mean the app
    works: only the F19 browser cases prove that clicking a tab switches the
    page and that exactly one page is visible.
    """
    source = str(source or "")
    problems = []
    if not ROOT.search(source):
        problems.append('frontend/src/App.jsx must render a single <main className="app"> root')
    if not NAV.search(source):
        problems.append('frontend/src/App.jsx must render the shared <nav className="tabs"> row')
    if not ALERT.search(source):
        problems.append('frontend/src/App.jsx must surface request errors in a role="alert" element')
    if require_css_import and not CSS_IMPORT.search(source):
        problems.append('frontend/src/App.jsx must import "./App.css" so the interface is styled')
    if not ACTIVE_CLASS.search(source):
        problems.append('frontend/src/App.jsx must mark the active tab with the shared tab--active class')

    state = tab_state(source)
    resources = list(getattr(contract, "resources", []) or [])
    for resource in resources:
        name = resource.name
        page = f"<{resource.page_name}"
        if page not in source:
            problems.append(f"frontend/src/App.jsx does not render {page}>")
            continue
        if source.count(page) > 1:
            problems.append(
                f"frontend/src/App.jsx renders {page}> more than once, so the page is not gated"
            )
        if state["gated"].get(name, 0) != 1:
            problems.append(
                f'frontend/src/App.jsx must gate {page}> behind `active === "{name}"` exactly once'
            )
        if state["switched"].get(name, 0) != 1:
            problems.append(
                f'frontend/src/App.jsx must switch to {name}: onClick={{() => setActive("{name}")}}'
            )
        if state["current"].get(name, 0) != 1:
            problems.append(
                f'frontend/src/App.jsx must mark the {name} tab with aria-current="page" when active'
            )
    return problems


def is_canonical(source, contract):
    return not canonical_shell_errors(source, contract)


def default_app_config(contract):
    """The generated page copy, written by the scaffold before any model runs."""
    from core.domain import plural_name

    described = ", ".join(resource.name.replace("_", " ") for resource in contract.resources)
    lines = [
        "// Page copy for the application shell.",
        "// Labels and subtitle are presentation only: the shell, the pages and the",
        "// CRUD controller are generated, so this file cannot affect navigation.",
        'export const APP_SUBTITLE = "Manage ' + described + ' in one place.";',
        "",
        "export const PAGE_LABELS = {",
    ]
    for resource in contract.resources:
        lines.append(f'  {resource.name}: "{plural_name(resource.model).capitalize()}",')
    lines.append("};")
    lines.append("")
    return "\n".join(lines)


def app_config_errors(source, contract):
    """Every way the page copy fails its own (small) contract."""
    source = str(source or "")
    problems = []
    if not APP_SUBTITLE_EXPORT.search(source):
        problems.append("frontend/src/appConfig.js must export a const APP_SUBTITLE string")
    if not PAGE_LABELS_EXPORT.search(source):
        problems.append("frontend/src/appConfig.js must export a const PAGE_LABELS object")
        return problems
    for resource in getattr(contract, "resources", []) or []:
        # A model may quote the keys ("project": "Projects") or leave them bare;
        # both are the same object literal, so both are accepted.
        if not re.search(rf"['\"]?\b{re.escape(resource.name)}\b['\"]?\s*:", source):
            problems.append(f"frontend/src/appConfig.js must label the {resource.name} page")
    return problems
