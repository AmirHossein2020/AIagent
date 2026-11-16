"""Static control inventory for the F17 audit (read-only).

For every generated domain this records, per resource field, the control that the
add form and the inline editor actually render, so the audit can distinguish a
usable control (select/date/number/checkbox) from a free-text stand-in
(for example a raw foreign-key id). It never modifies generated code.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "f17_audit" / "outputs"
DOMAINS = ["restaurant", "inventory", "appointment", "expense", "library"]

LABEL_RE = re.compile(
    r"<label className=\"(?P<label_class>[^\"]+)\">\s*<span>(?P<label>.*?)</span>\s*(?P<control><[a-zA-Z]+[^>]*>)",
    re.S,
)


def controls(source):
    found = []
    for match in LABEL_RE.finditer(source):
        control = match.group("control")
        tag = re.match(r"<([a-zA-Z]+)", control).group(1).lower()
        attrs = {}
        for name in ("type", "step", "min", "max", "required", "placeholder", "readOnly"):
            value = re.search(rf"\b{name}=(?:\"([^\"]*)\"|\{{([^}}]*)\}})", control)
            if value:
                attrs[name] = (value.group(1) or value.group(2) or "").strip()
        found.append(
            {
                "label": re.sub(r"\s+", " ", match.group("label")).strip(),
                "label_class": match.group("label_class"),
                "tag": tag,
                "attrs": attrs,
                "control": re.sub(r"\s+", " ", control)[:180],
            }
        )
    return found


def classify(field, control):
    """Return the audit verdict for one field/control pair."""
    if control is None:
        return "missing"
    tag = control["tag"]
    kind = control["attrs"].get("type", "")
    relation = field.get("relation") or ""
    if relation == "fk":
        if tag == "select":
            return "fk-select"
        if control["attrs"].get("placeholder", "").lower().startswith("id of an existing"):
            return "fk-raw-id-input"
        return "fk-other"
    if relation == "m2m":
        if tag in {"select", "input"} and "comma" in control["label"].lower():
            return "m2m-raw-ids-input"
        return "m2m-other"
    type_ = field.get("type")
    if field.get("choices"):
        if tag == "select":
            return "choices-select"
        return f"choices-{tag}-{kind or 'text'}"
    expected = {
        "date": "date",
        "datetime": "datetime-local",
        "int": "number",
        "float": "number",
        "decimal": "number",
        "bool": "checkbox",
        "text": "textarea",
    }.get(type_)
    if tag == "input" and kind == expected:
        if expected == "number" and "step" not in control["attrs"]:
            return "number-without-step"
        return f"{expected}-ok"
    if tag == "input" and kind == "text" and expected != "text":
        return f"{kind or 'text'}-instead-of-{expected}"
    return f"{tag}-{kind or 'text'}-for-{type_}"


def domain_report(domain):
    base = OUT / domain
    outputs = sorted((base / "output").glob("*"))
    if not outputs:
        return {"domain": domain, "error": "no generated output"}
    project = outputs[0]
    trace = json.loads((base / "scenario_trace.json").read_text(encoding="utf-8"))
    src = project / "frontend" / "src"
    rows = []
    for resource in trace["contract"]["resources"]:
        form_name, list_name, item_name = resource["components"]
        form_source = (src / "components" / f"{form_name}.jsx").read_text(encoding="utf-8")
        item_source = (src / "components" / f"{item_name}.jsx").read_text(encoding="utf-8")
        form_controls = controls(form_source)
        edit_controls = controls(item_source)
        for field in resource["fields"]:
            label = field["name"].replace("_", " ").capitalize()
            add = next((c for c in form_controls if c["label"].startswith(label)), None)
            edit = next((c for c in edit_controls if c["label"].startswith(label)), None)
            rows.append(
                {
                    "resource": resource["name"],
                    "field": field["name"],
                    "type": field.get("type"),
                    "relation": field.get("relation"),
                    "required": field.get("required"),
                    "choices": field.get("choices"),
                    "add_control": add,
                    "edit_control": edit,
                    "add_verdict": classify(field, add),
                    "edit_verdict": classify(field, edit),
                }
            )
    return {
        "domain": domain,
        "project": str(project),
        "rows": rows,
        "app_uses_controller": "useResources" in (src / "App.jsx").read_text(encoding="utf-8"),
    }


def main():
    reports = [domain_report(domain) for domain in DOMAINS]
    (ROOT / "f17_audit" / "field_controls.json").write_text(
        json.dumps(reports, indent=2), encoding="utf-8"
    )
    lines = ["| Domain | Resource | Field | Type | Add control | Edit control |", "| --- | --- | --- | --- | --- | --- |"]
    for report in reports:
        if "rows" not in report:
            lines.append(f"| {report['domain']} | — | — | — | {report['error']} | — |")
            continue
        for row in report["rows"]:
            lines.append(
                "| {domain} | {resource} | {field} | {type}{relation} | {add} | {edit} |".format(
                    domain=report["domain"],
                    resource=row["resource"],
                    field=row["field"],
                    type=row["type"],
                    relation=f" ({row['relation']})" if row["relation"] else "",
                    add=row["add_verdict"],
                    edit=row["edit_verdict"],
                )
            )
    (ROOT / "f17_audit" / "field_controls.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for report in reports:
        if "rows" not in report:
            print(report["domain"], "ERROR", report["error"])
            continue
        verdicts = {}
        for row in report["rows"]:
            verdicts[row["add_verdict"]] = verdicts.get(row["add_verdict"], 0) + 1
            verdicts["edit:" + row["edit_verdict"]] = verdicts.get("edit:" + row["edit_verdict"], 0) + 1
        print(report["domain"], json.dumps(verdicts, sort_keys=True))


if __name__ == "__main__":
    main()
