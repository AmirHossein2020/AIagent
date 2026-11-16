"""Find generated projects and the contract they were generated from.

The browser scenarios need the same contract the generators used: resource
names, field types, relations and choices. Every F18 run left a trace next to
the generated project (``scenario_trace.json`` for the deterministic domains,
``llm_trace.json`` for real-LLM runs), so the trace is the source of truth.

A project without a trace is still usable: the contract is rebuilt from the
generated ``fieldSchema.js``, which is what the frontend renders.
"""

import json
import re
from pathlib import Path

from core.domain import contract_from_plan

ROOT = Path(__file__).resolve().parents[1]
F18 = ROOT / "f18_audit"

# A domain is a label; the project directory is discovered, so a regenerated
# project is picked up without editing this table.
DETERMINISTIC = ("restaurant", "inventory", "appointment", "expense", "library")
LLM_SCENARIOS = {
    "llm:project": F18 / "llm_project",
    "llm:learning": F18 / "llm_learning",
    # F20 regenerated the same two domains from the fixed pipeline. They are
    # separate labels so an old, known-bad application can never be mistaken
    # for the fresh evidence.
    "llm:f20-project": ROOT / "f20_audit" / "llm_project_shell",
    "llm:f20-learning": ROOT / "f20_audit" / "llm_learning_shell",
}

_TRACE_KEYS = ("plan", "planner_output")


def _pick(output_dir, trace_path=None):
    """Choose the generated project a trace describes, not merely the newest.

    Two generations of a domain live side by side (an F17 project and its F18
    replacement), and directory timestamps do not tell them apart. The trace
    names the project that was generated, so that directory wins.
    """
    output_dir = Path(output_dir)
    children = [item for item in output_dir.iterdir() if item.is_dir()] if output_dir.exists() else []
    if not children:
        raise FileNotFoundError(f"no generated project in {output_dir}")
    if trace_path and Path(trace_path).exists():
        try:
            trace = json.loads(Path(trace_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            trace = {}
        plan = _plan_from_trace(trace) or {}
        name = plan.get("project_name")
        if name and (output_dir / name).is_dir():
            return output_dir / name
    if len(children) > 1:
        children.sort(key=lambda item: item.stat().st_mtime)
        return children[-1]
    return children[0]


def discover_projects():
    """label -> generated project directory, both deterministic and real-LLM."""
    projects = {}
    for domain in DETERMINISTIC:
        base = F18 / "outputs" / domain
        projects[domain] = _pick(base / "output", base / "scenario_trace.json")
    # F20 regenerated the same five domains from the fixed generator. They keep
    # their own labels so a fresh project is never confused with the F18
    # artifact that F19 measured, and so both remain runnable side by side.
    for domain in DETERMINISTIC:
        base = ROOT / "f20_audit" / "deterministic" / domain
        if (base / "output").exists():
            projects[f"f20:{domain}"] = _pick(base / "output", base / "scenario_trace.json")
    for label, scenario_dir in LLM_SCENARIOS.items():
        output = scenario_dir / "output"
        if output.exists():
            projects[label] = _pick(output, scenario_dir / "llm_trace.json")
    return projects


def _trace_for(project):
    project = Path(project)
    for directory in (project.parent, project.parent.parent):
        for candidate in sorted(directory.glob("*trace*.json")):
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if any(key in data for key in _TRACE_KEYS):
                return data
    return None


def _plan_from_trace(trace):
    for key in _TRACE_KEYS:
        if isinstance(trace.get(key), dict):
            return trace[key]
    return None


_FIELD_ENTRY = re.compile(
    r'name:\s*"(?P<name>[A-Za-z_][A-Za-z0-9_]*)",\s*'
    r'type:\s*"(?P<type>[a-z]+)",.*?'
    r'choices:\s*\[(?P<choices>[^\]]*)\],.*?'
    r'relation:\s*"(?P<relation>[^"]*)",.*?'
    r'relatedTo:\s*"(?P<related_to>[^"]*)",.*?'
    r'default:\s*(?P<default>[^\n]+),',
    re.S,
)
_RESOURCE_BLOCK = re.compile(r"^\s{2}([A-Za-z_][A-Za-z0-9_]*): \[$", re.M)


def _plan_from_schema(project):
    """Rebuild a minimal plan from the generated metadata file."""
    schema = (Path(project) / "frontend" / "src" / "fieldSchema.js").read_text(encoding="utf-8")
    index = (Path(project) / "frontend" / "index.html").read_text(encoding="utf-8")
    title = re.search(r"<title>(.*?)</title>", index, re.S)
    project_name = (title.group(1).strip() if title else "Generated App") or "Generated App"
    resources = []
    starts = [(match.start(), match.group(1)) for match in _RESOURCE_BLOCK.finditer(schema)]
    for position, (start, name) in enumerate(starts):
        end = starts[position + 1][0] if position + 1 < len(starts) else len(schema)
        block = schema[start:end]
        fields = []
        for match in _FIELD_ENTRY.finditer(block):
            choices = [
                choice.strip().strip('"').strip("'")
                for choice in match.group("choices").split(",")
                if choice.strip()
            ]
            raw_default = match.group("default").strip()
            default = None if raw_default == "null" else json.loads(raw_default)
            field = {
                "name": match.group("name"),
                "type": match.group("type"),
                "required": "required: true" in block[: match.end()],
            }
            if choices:
                field["choices"] = choices
            if match.group("relation"):
                field["relation"] = match.group("relation")
                field["related_to"] = match.group("related_to")
            if default is not None:
                field["default"] = default
            fields.append(field)
        resources.append({"name": name, "fields": fields})
    return {"project_name": project_name, "project_type": "full_stack", "resources": resources}


def load_contract(project):
    """The contract a generated project was built from, with its origin."""
    trace = _trace_for(project)
    plan = _plan_from_trace(trace) if trace else None
    if plan:
        contract = contract_from_plan(plan)
        return contract, "trace"
    contract = contract_from_plan(_plan_from_schema(project))
    return contract, "fieldSchema.js"


def frontend_title(project):
    index = (Path(project) / "frontend" / "index.html").read_text(encoding="utf-8")
    match = re.search(r"<title>(.*?)</title>", index, re.S)
    return match.group(1).strip() if match else ""
