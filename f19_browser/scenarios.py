"""The browser scenarios: what a user does, and what the DOM must show.

Each group records one case per assertion with the page, the control, the
action, the expectation and what actually happened. Nothing here proves
behaviour from an API response: the API is used only to seed large fixtures and
to check that the UI agrees with what the server stored.
"""

import re
import time
from collections import Counter

from f19_browser.browser import NAV_BUTTONS, sample_value

TIMEZONE = "Asia/Tehran"
RAW_ID = re.compile(r"#\d+")


# --------------------------------------------------------------------- helpers
def field_kind(field):
    if field.relation:
        return field.relation
    return field.type


def resource_kinds(resource):
    return sorted({field_kind(field) for field in resource.fields})


def resource_with(contract, predicate):
    for resource in contract.resources:
        if predicate(resource):
            return resource
    return None


def crud_resource(contract):
    """A resource a user can create freely: a text field, no required relation.

    Preferring a resource with no required foreign key keeps create/edit/delete
    independent of fixture order; the marker text makes each record findable in
    the rendered list.
    """
    def has_text(resource):
        return marker_field(resource) is not None

    def free(resource):
        return not any(field.required and field.relation for field in resource.fields)

    for resource in contract.resources:
        if has_text(resource) and free(resource):
            return resource
    for resource in contract.resources:
        if has_text(resource):
            return resource
    return contract.resources[0]


def marker_field(resource):
    """The field that carries a unique, visible marker for a record."""
    for field in resource.fields:
        if field.relation == "" and field.type in {"str", "text"}:
            return field
    return None


def title_field(resource):
    return marker_field(resource) or resource.fields[0]


def find_item(s, resource, needle):
    for index, text in enumerate(s.item_texts(resource)):
        if needle in text:
            return index
    return -1


def new_item_row(s, resource, before):
    """The row that appeared since ``before`` was captured: ``(index, text)``.

    Rows are compared as a multiset, so a record whose rendered text is
    identical to an earlier one (same relation, same sample values) is still
    recognised as the added row instead of being mistaken for a stale row.
    """
    seen = Counter(before)
    running = Counter()
    for index, text in enumerate(s.item_texts(resource)):
        running[text] += 1
        if running[text] > seen.get(text, 0):
            return index, text
    return -1, ""


def new_item_text(s, resource, before):
    """The text of the row that appeared since ``before`` was captured."""
    return new_item_row(s, resource, before)[1]


def item_text(s, resource, needle):
    index = find_item(s, resource, needle)
    return s.item_texts(resource)[index] if index >= 0 else ""


def fill_required(s, resource, marker=None, skip=None):
    """Fill every required field of the create form, for flows that are not
    about field coverage (rapid submit, relation selection)."""
    title = title_field(resource)
    for field in resource.fields:
        if not field.required or field.name == skip:
            continue
        if field.name == title.name and marker:
            s.fill(field, f"{resource.name}-new", value=marker)
        else:
            s.fill(field, f"{resource.name}-new", index=0)


def wait_for_text(s, resource, needle, timeout=15.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if find_item(s, resource, needle) >= 0:
            return True
        time.sleep(0.1)
    return False


def create_record(s, resource, index=0, required_only=False, override=None, timeout=20.0):
    """Create one record through the form. Returns a dict describing the run."""
    s.activate(resource)
    before = s.items(resource).count()
    expected = {}
    actions = []
    error = ""
    try:
        for field in resource.fields:
            if required_only and not field.required:
                continue
            if override and field.name in override:
                label, action = s.fill(field, f"{resource.name}-new", value=override[field.name], index=index)
            else:
                label, action = s.fill(field, f"{resource.name}-new", index=index)
            expected[field.name] = label
            actions.append(f"{field.name}: {action}")
        s.submit_create(resource)
        created = s.wait_for_items(resource, before + 1, timeout=timeout)
    except Exception as failure:  # noqa: BLE001 - recorded, not raised
        created = False
        error = f"{type(failure).__name__}: {failure}"
    after = s.items(resource).count()
    alert = ""
    if not created:
        alerts = s.page.locator('[role="alert"]').all_inner_texts()
        alert = " | ".join(text.strip() for text in alerts if text.strip())
        if not alert:
            console, network = s.pending_errors()
            trail = network[-2:] or console[-2:] or s.responses[-5:] or ["no request seen"]
            alert = "no alert; " + " / ".join(trail)
    return {
        "ok": created,
        "before": before,
        "after": after,
        "expected": expected,
        "actions": actions,
        "alert": alert,
        "error": error,
    }


def edit_record(s, resource, needle, changes=None):
    """Open the inline editor for one record, change fields, save, verify."""
    index = find_item(s, resource, needle)
    if index < 0:
        return {"ok": False, "reason": f"record {needle!r} is not in the list"}
    item = s.open_edit(resource, index)
    prefix = s.edit_prefix(item, resource)
    if not prefix:
        return {"ok": False, "reason": "the inline editor rendered no field control ids"}
    applied = {}
    try:
        for field in resource.fields:
            if changes and field.name in changes:
                label, action = s.fill(field, prefix, value=changes[field.name])
            elif changes:
                continue
            else:
                label, action = None, None
            if label is not None:
                applied[field.name] = (label, action)
        s.save_edit(item)
    except Exception as failure:  # noqa: BLE001
        return {"ok": False, "reason": f"{type(failure).__name__}: {failure}", "prefix": prefix}
    return {"ok": True, "prefix": prefix, "applied": applied, "index": index}


# ------------------------------------------------------------------ navigation
def navigation(s):
    group = "A. navigation"
    project = s.contract.project_name
    s.goto("/")
    s.check(
        group,
        "shell renders the project heading",
        project.lower() in s.heading.lower(),
        f"an h1 containing {project!r}",
        s.heading,
        page_label="/",
        action="load the application",
    )
    s.check(
        group,
        "document title names the project",
        project.lower() in s.title().lower(),
        f"a <title> containing {project!r}",
        s.title(),
        page_label="/",
    )
    root = s.shell_root()
    s.check(
        group,
        "the shell uses the shared main.app root element",
        root == "main.app",
        'a <main class="app"> shell root, as the frontend template renders',
        root or "no .app root rendered",
        page_label="/",
        action="inspect the document root",
    )
    tabs = s.tabs()
    s.check(
        group,
        "the shell offers one navigation control per resource",
        len(tabs) == len(s.contract.resources),
        f"{len(s.contract.resources)} navigation controls, one per resource",
        f"{len(tabs)} controls: {tabs}"
        if tabs
        else "no navigation controls: every page is rendered at once",
        page_label="/",
        action="count the navigation controls",
    )
    for resource in s.contract.resources:
        ok, detail = s.activate(resource)
        section = s.section(resource)
        found = section.count() > 0 and section.is_visible()
        s.check(
            group,
            f"{resource.name} page opens",
            ok and found,
            f"a visible page for {resource.name}",
            detail if not found else "visible",
            page_label=f"{resource.name} page",
            action="click its navigation control",
        )
        if not found:
            continue
        heading = section.locator("h2").inner_text().strip()
        s.check(
            group,
            f"{resource.name} page heading",
            heading.lower() == resource.model.lower(),
            resource.model,
            heading,
            page_label=f"{resource.name} page",
        )
        s.check(
            group,
            f"{resource.name} page renders its form and list",
            section.locator("form.item-form").count() > 0
            and (section.locator("ul.item-list").count() > 0 or section.locator(".empty-state").count() > 0),
            "a create form plus a list or empty state",
            "form and list present"
            if section.locator("form.item-form").count()
            else "form missing",
            page_label=f"{resource.name} page",
        )
    s.check(
        group,
        "no console or network errors while navigating",
        not s.pending_errors()[0] and not s.pending_errors()[1],
        "no errors",
        str(s.pending_errors())[:600],
        page_label="/",
    )
    _navigation_state(s, group)


def _navigation_state(s, group):
    """One page at a time, and a tab row that says which page that is.

    The F19 brief asks for navigation, and F20 made the shell contract explicit:
    rendering every page at once, or leaving the active tab unmarked, is a
    navigation defect even though the data is visible somewhere on the page.
    """
    resources = list(s.contract.resources)
    first = resources[0]
    s.activate(first)
    pages = s.visible_pages()
    s.check(
        group,
        "exactly one resource page is visible at a time",
        len(pages) == 1,
        "one visible page",
        f"{len(pages)} visible: {pages}",
        page_label=f"{first.name} page",
        action="open the first page and count the rendered pages",
    )
    current = s.active_tabs()
    s.check(
        group,
        "the active tab is marked as the current page",
        len(current) == 1,
        "exactly one tab with aria-current=page",
        f"{len(current)} marked: {current}",
        page_label=f"{first.name} page",
        action="read aria-current from the tab row",
    )
    if len(resources) < 2:
        return
    second = resources[1]
    s.activate(second)
    switched = s.visible_pages()
    marked = s.active_tabs()
    s.check(
        group,
        "clicking a tab swaps the visible page and the current tab",
        len(switched) == 1
        and second.model in switched
        and first.model not in switched
        and len(marked) == 1,
        f"only {second.model} visible, its tab marked current",
        f"visible={switched}, current={marked}",
        page_label=f"{second.name} page",
        action=f"click the {second.name} tab after opening {first.name}",
    )


def empty_state(s):
    group = "F. reliability / empty collection"
    resource = s.contract.resources[0]
    s.activate(resource)
    _wait_for_settled(s, resource)
    empty = s.section(resource).locator(".empty-state").all_inner_texts()
    items = s.items(resource).count()
    s.check(
        group,
        "empty collection shows an empty state",
        items == 0 and any("No records" in text for text in empty),
        "an empty list with a 'No records yet' message",
        f"{items} items, states={empty}",
        page_label=f"{resource.name} page",
        action="open a fresh application",
    )


# -------------------------------------------------------------- field controls
def field_controls(s):
    group = "B. field controls"
    for resource in s.contract.resources:
        s.activate(resource)
        for field in resource.fields:
            shape = s.control_shape(field, f"{resource.name}-new")
            expected = _expected_shape(field)
            s.check(
                group,
                f"create form: {resource.name}.{field.name} ({field_kind(field)})",
                shape == expected,
                f"{expected[0]}{'[' + expected[1] + ']' if expected[1] else ''}",
                shape,
                page_label=f"{resource.name} page",
                control=f"{resource.name}-new-{field.name}",
                action="inspect the control the form renders",
            )

    # One record per resource, in dependency order, with every field filled by
    # the interface itself.
    pending = list(s.contract.resources)
    seeded = {}
    for _pass in range(len(pending)):
        progressed = False
        for resource in list(pending):
            outcome = create_record(s, resource, index=len(seeded))
            if outcome["ok"]:
                pending.remove(resource)
                seeded[resource.name] = outcome
                progressed = True
                missing = [
                    name
                    for name, shown in outcome["expected"].items()
                    if shown and shown not in " ".join(s.item_texts(resource))
                ]
                s.check(
                    group,
                    f"create form: {resource.name} saves every filled field",
                    not missing,
                    "the new record shows every value entered",
                    f"missing from the list: {missing}" if missing else "all values shown",
                    page_label=f"{resource.name} page",
                    action=", ".join(outcome["actions"]),
                )
            else:
                s.check(
                    group,
                    f"create form: {resource.name} saves every filled field",
                    False,
                    "the record is created and listed",
                    outcome["alert"] or outcome["error"] or f"{outcome['before']} -> {outcome['after']} items",
                    page_label=f"{resource.name} page",
                    action=", ".join(outcome["actions"]),
                )
        if not progressed:
            break
    for resource in pending:
        s.skip(
            group,
            f"create form: {resource.name} saves every filled field",
            "a required relation had no selectable option, so the record could not be created",
            page_label=f"{resource.name} page",
        )

    # The same controls must exist in the inline editor, with the same shapes.
    for resource in s.contract.resources:
        if s.items(resource).count() == 0:
            continue
        item = s.open_edit(resource, 0)
        prefix = s.edit_prefix(item, resource)
        for field in resource.fields:
            shape = s.control_shape(field, prefix) if prefix else None
            expected = _expected_shape(field)
            s.check(
                group,
                f"edit form: {resource.name}.{field.name} ({field_kind(field)})",
                shape == expected,
                f"{expected[0]}{'[' + expected[1] + ']' if expected[1] else ''}",
                shape,
                page_label=f"{resource.name} page",
                control=f"{prefix}-{field.name}",
                action="open the inline editor and inspect the control",
            )
        item.locator("form.item__edit button:has-text('Cancel')").click()


def _sample_variants(s, field, kind):
    """Every value the seeder may have typed for this field, as displayed."""
    variants = []
    for index in range(3):
        sample = str(sample_value(field, index))
        if kind == "datetime":
            variants.append(s.page.evaluate("value => new Date(value).toLocaleString()", sample))
        elif kind in {"decimal", "float"}:
            variants.extend([sample, sample.rstrip("0").rstrip(".")])
        elif kind == "date":
            variants.append(sample[:10])
        else:
            variants.append(sample)
    return variants


def _expected_shape(field):
    if field.relation == "fk":
        return ("select", None)
    if field.relation == "m2m":
        return ("group", None)
    if field.choices:
        # A constrained value is a `<select>` even when its type is str.
        return ("select", None)
    mapping = {
        "str": ("input", "text"),
        "email": ("input", "text"),
        "text": ("textarea", None),
        "int": ("input", "number"),
        "float": ("input", "number"),
        "decimal": ("input", "number"),
        "bool": ("input", "checkbox"),
        "date": ("input", "date"),
        "datetime": ("input", "datetime-local"),
    }
    return mapping.get(field.type, ("input", "text"))


def typed_values(s):
    """Display checks for the types whose value must survive the round trip."""
    group = "B. field controls / typed values"
    for resource in s.contract.resources:
        text = " ".join(s.item_texts(resource))
        if not text:
            continue
        for field in resource.fields:
            kind = field_kind(field)
            if field.relation or kind in {"str", "text"}:
                continue
            if field.choices:
                expected = str(field.choices[0])
            elif kind == "bool":
                expected = "Yes"
            elif kind == "datetime":
                expected = "one of the typed times, in local format"
            elif kind in {"decimal", "float"}:
                expected = "one of 12.50 / 99.95 / 150.00"
            else:
                expected = "one of the typed values"
            present = any(variant in text for variant in _sample_variants(s, field, kind))
            s.check(
                group,
                f"list: {resource.name}.{field.name} ({kind}) shows the saved value",
                present,
                expected,
                text[:400],
                page_label=f"{resource.name} page",
                control=f"{resource.name}.{field.name}",
                action="read the record row",
            )


# ------------------------------------------------------------------------ CRUD
def crud(s):
    group = "C. CRUD"
    resource = crud_resource(s.contract)
    s.activate(resource)
    field = marker_field(resource)
    if field is None:
        s.skip(group, "create, edit and delete records", f"{resource.name} has no text field to identify a record")
        return
    start = s.items(resource).count()
    marker_a = f"F19 Crud A {int(time.time()) % 100000}"
    marker_b = f"F19 Crud B {int(time.time()) % 100000}"

    first = create_record(s, resource, override={field.name: marker_a})
    s.check(
        group,
        "create adds exactly one record",
        first["ok"] and first["after"] == first["before"] + 1,
        f"{start + 1} records after one create",
        f"{first['before']} -> {first['after']}" + (f" ({first['alert']})" if first["alert"] else ""),
        page_label=f"{resource.name} page",
        control=field.name,
        action=f"fill {field.name} and submit the form",
    )
    second = create_record(s, resource, index=1, override={field.name: marker_b})
    s.check(
        group,
        "a second create leaves the first record intact",
        second["ok"] and find_item(s, resource, marker_a) >= 0,
        "two distinct records",
        f"items={s.items(resource).count()}, first present={find_item(s, resource, marker_a) >= 0}",
        page_label=f"{resource.name} page",
    )

    edited_marker = f"F19 Edited {int(time.time()) % 100000}"
    edit = edit_record(s, resource, marker_a, changes={field.name: edited_marker})
    updated = _wait_for_marker(s, resource, edited_marker)
    s.check(
        group,
        "edit updates the row immediately",
        edit["ok"] and updated and find_item(s, resource, marker_a) < 0,
        "the row shows the edited value",
        edit.get("reason") or ("updated" if updated else s.item_texts(resource)[:3]),
        page_label=f"{resource.name} page",
        control=field.name,
        action="open edit, change the title, save",
    )
    count_after_edit = s.items(resource).count()
    s.check(
        group,
        "edit does not duplicate the record",
        count_after_edit == second["after"],
        f"{second['after']} records",
        count_after_edit,
        page_label=f"{resource.name} page",
    )

    s.goto("/")
    s.activate(resource)
    _wait_for_settled(s, resource)
    persisted = find_item(s, resource, edited_marker) >= 0 and find_item(s, resource, marker_b) >= 0
    s.check(
        group,
        "records persist across a reload",
        persisted,
        "both records after reload",
        s.item_texts(resource)[:3],
        page_label=f"{resource.name} page",
        action="reload the application",
    )

    before_delete = s.items(resource).count()
    s.delete_item(resource, find_item(s, resource, marker_b))
    removed = _wait_for_count(s, resource, before_delete - 1)
    s.check(
        group,
        "delete removes only the chosen record",
        removed and find_item(s, resource, marker_b) < 0 and find_item(s, resource, edited_marker) >= 0,
        "the deleted record is gone and the other one remains",
        f"count={s.items(resource).count()}, other present={find_item(s, resource, edited_marker) >= 0}",
        page_label=f"{resource.name} page",
        action="click Delete on one record",
    )

    records, detail = _api_list(s, resource)
    s.check(
        group,
        "the list matches the server after create, edit and delete",
        records is not None and len(records) == s.items(resource).count(),
        "the DOM count equals the API count",
        detail or f"api={len(records)}, dom={s.items(resource).count()}",
        page_label=f"{resource.name} page",
        backend=detail or f"GET /api/{resource.api_path}/ -> {len(records)} records",
    )


def _wait_for_marker(s, resource, marker, timeout=15.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if find_item(s, resource, marker) >= 0:
            return True
        time.sleep(0.1)
    return False


def _wait_for_settled(s, resource, timeout=15.0):
    """Wait until the list has rendered records or its settled empty state.

    The generated list renders its loading placeholder with the same
    ``.empty-state`` class (``role="status"``), so an empty state only counts
    once that placeholder is gone; otherwise the very first paint would look
    like a finished, empty list.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        section = s.section(resource)
        if s.items(resource).count() > 0:
            return True
        if section.locator(".empty-state").count() and not section.locator(
            ".empty-state[role='status']"
        ).count():
            return True
        time.sleep(0.1)
    return False


def _wait_for_count(s, resource, count, timeout=15.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if s.items(resource).count() == count:
            return True
        time.sleep(0.1)
    return False


def _api_list(s, resource):
    from f19_browser.api import Api

    api = Api(s.result.servers["api_url"])
    return api.list(resource)


# ---------------------------------------------------------------- relationships
def relationships(s):
    group = "D. relationships"
    fk_resource = resource_with(
        s.contract, lambda resource: any(f.relation == "fk" for f in resource.fields)
    )
    if fk_resource:
        _check_foreign_key(s, group, fk_resource)
    else:
        s.skip(group, "a foreign key stores a selected record", "this domain has no foreign key")

    optional = None
    for resource in s.contract.resources:
        for field in resource.fields:
            if field.relation == "fk" and not field.required:
                optional = (resource, field)
                break
        if optional:
            break
    if optional:
        _check_optional_clear(s, group, *optional)
    else:
        s.skip(group, "an optional relation can be cleared", "this domain has no optional foreign key")

    m2m_resource = resource_with(s.contract, lambda resource: any(f.relation == "m2m" for f in resource.fields))
    if m2m_resource:
        _check_many_to_many(s, group, m2m_resource)
    else:
        s.skip(group, "a many-to-many relation can be selected", "this domain has no many-to-many field")


def _check_foreign_key(s, group, resource):
    field = next(f for f in resource.fields if f.relation == "fk")
    related = s.contract.get(field.related_to)
    if related is not None:
        existing, _ = _api_list(s, related)
        if not existing or len(existing) < 2:
            # Two options are needed to prove a relation can also be changed;
            # the second record is created through its own form.
            for index in range(2 - (len(existing) if existing else 0)):
                create_record(s, related, index=index)
    s.activate(resource)
    select = s.control(field, f"{resource.name}-new")
    s.wait_for_options(select)
    options = [text.strip() for text in select.locator("option").all_inner_texts()]
    if len(options) < 2:
        s.skip(group, f"{resource.name}.{field.name} stores a selected record", "no related record exists to select")
        return
    before = s.item_texts(resource)
    outcome = create_record(s, resource, index=2)
    row, text = new_item_row(s, resource, before)
    label = str(outcome["expected"].get(field.name, ""))
    s.check(
        group,
        f"{resource.name}.{field.name} stores a selected record",
        outcome["ok"] and label in text,
        f"the row shows the relation label {label!r}",
        text or outcome["alert"] or outcome["error"],
        page_label=f"{resource.name} page",
        control=f"{field.name}",
        action="select the first related record and submit",
    )
    s.check(
        group,
        f"{resource.name}.{field.name} shows a label, not a raw id",
        bool(text) and not RAW_ID.search(text),
        "the related record's label",
        text[-200:],
        page_label=f"{resource.name} page",
    )

    # Change the relation on the same record.
    if not text:
        return
    if len(options) > 2:
        other = options[2]
        index = row if row >= 0 else 0
        item = s.open_edit(resource, index)
        prefix = s.edit_prefix(item, resource)
        s.select_option(item.locator(f"#{prefix}-{field.name}"), index=1)
        s.save_edit(item)
        new_text = ""
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            rows = s.item_texts(resource)
            if index < len(rows) and other in rows[index]:
                new_text = rows[index]
                break
            if other in " ".join(rows):
                new_text = " ".join(rows)
                break
            time.sleep(0.1)
        s.check(
            group,
            f"{resource.name}.{field.name} can be changed in the editor",
            other in new_text,
            f"the row shows {other!r}",
            new_text or "no row",
            page_label=f"{resource.name} page",
            control=f"{field.name}",
            action="open edit and pick a different related record",
        )
    else:
        s.skip(group, f"{resource.name}.{field.name} can be changed in the editor", "only one related record exists")


def _check_optional_clear(s, group, resource, field):
    s.activate(resource)
    before_rows = s.item_texts(resource)
    outcome = create_record(s, resource, index=3)
    row, text = new_item_row(s, resource, before_rows)
    if not outcome["ok"] or not text:
        s.check(
            group,
            f"{resource.name}.{field.name} can be cleared",
            False,
            "a record with the optional relation set",
            outcome["alert"] or outcome["error"] or "the new row was not found",
        )
        return
    selected_label = str(outcome["expected"].get(field.name, ""))
    index = row if row >= 0 else 0
    item = s.open_edit(resource, index)
    prefix = s.edit_prefix(item, resource)
    s.select_option(item.locator(f"#{prefix}-{field.name}"), value="")
    s.save_edit(item)
    after_text = ""
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        if item.locator("form.item__edit").count() == 0:
            rows = s.item_texts(resource)
            if index < len(rows):
                after_text = rows[index]
            break
        time.sleep(0.1)
    s.check(
        group,
        f"{resource.name}.{field.name} can be cleared",
        bool(after_text) and "—" in after_text and (not selected_label or selected_label not in after_text),
        "the row shows no related record",
        after_text or "no row",
        page_label=f"{resource.name} page",
        control=field.name,
        action="open edit and choose the empty option",
    )


def _check_many_to_many(s, group, resource):
    field = next(f for f in resource.fields if f.relation == "m2m")
    related = s.contract.get(field.related_to)
    records, detail = _api_list(s, related) if related else ([], "the related resource is not in the contract")
    if not records or len(records) < 2:
        s.skip(
            group,
            f"{resource.name}.{field.name} links several records",
            f"the related resource has {0 if not records else len(records)} record(s): {detail}",
        )
        return
    title = title_field(resource)
    marker = f"F19 M2M {int(time.time()) % 100000}"
    s.activate(resource)
    fill_required(s, resource, marker=marker, skip=field.name)
    group_locator = s.control(field, f"{resource.name}-new")
    deadline = time.monotonic() + 8
    while group_locator.locator("input[type=checkbox]").count() == 0 and time.monotonic() < deadline:
        time.sleep(0.1)
    boxes = group_locator.locator("input[type=checkbox]")
    if boxes.count() < 2:
        s.skip(group, f"{resource.name}.{field.name} links several records", "fewer than two checkboxes rendered")
        return
    labels = []
    for offset in range(2):
        boxes.nth(offset).check()
        labels.append(boxes.nth(offset).locator("xpath=following-sibling::span").inner_text().strip())
    before_rows = s.item_texts(resource)
    before_count = s.items(resource).count()
    s.submit_create(resource)
    created = s.wait_for_items(resource, before_count + 1)
    row, text = new_item_row(s, resource, before_rows)
    s.check(
        group,
        f"{resource.name}.{field.name} links several records",
        created and all(label in text for label in labels),
        f"the row lists {labels}",
        text or "no row",
        page_label=f"{resource.name} page",
        control=field.name,
        action="check two related records and submit",
    )
    index = row
    if index < 0:
        s.skip(group, f"{resource.name}.{field.name} can be changed in the editor", "the new row was not in the list")
        return
    item = s.open_edit(resource, index)
    prefix = s.edit_prefix(item, resource)
    editor = item.locator(f'[aria-labelledby="{prefix}-{field.name}-label"]')
    checkboxes = editor.locator("input[type=checkbox]")
    if checkboxes.count() < 2:
        s.skip(group, f"{resource.name}.{field.name} can be changed in the editor", "no checkboxes in the editor")
        return
    checkboxes.nth(1).uncheck()
    s.save_edit(item)
    after_text = ""
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        # The editor closes only after the server accepted the change; reading
        # the row while it is still a form would compare against form labels.
        if item.locator("form.item__edit").count() == 0:
            rows = s.item_texts(resource)
            if index < len(rows):
                after_text = rows[index]
            break
        time.sleep(0.1)
    s.check(
        group,
        f"{resource.name}.{field.name} can be changed in the editor",
        bool(after_text) and labels[1] not in after_text,
        f"only {labels[0]!r} remains linked",
        after_text or "no row",
        page_label=f"{resource.name} page",
        control=field.name,
        action="open edit and uncheck one related record",
    )


# ------------------------------------------------------------------ date & time
def datetime_local(s):
    group = "E. date and time"
    resource = resource_with(s.contract, lambda item: any(f.type == "datetime" for f in item.fields))
    if not resource:
        s.skip(group, "a browser-local datetime is stored as an instant", "this domain has no datetime field")
        return
    field = next(f for f in resource.fields if f.type == "datetime")
    typed = "2024-05-06T09:30"
    _datetime_flow(
        s,
        group,
        resource,
        field,
        typed,
        expected_note="a browser-local datetime is stored as an instant",
    )


def _datetime_flow(s, group, resource, field, typed, expected_note):
    s.activate(resource)
    expected_display = s.page.evaluate("value => new Date(value).toLocaleString()", typed)
    before = s.items(resource).count()
    outcome = create_record(s, resource, index=5, override={field.name: typed})
    text = item_text(s, resource, expected_display)
    s.check(
        group,
        f"{resource.name}.{field.name} displays the browser-local value",
        outcome["ok"] and expected_display in text,
        expected_display,
        text or outcome["alert"] or outcome["error"] or f"{before} -> {outcome['after']} items",
        page_label=f"{resource.name} page",
        control=field.name,
        action=f"type {typed} into the datetime control and submit",
    )

    expected_instant = s.page.evaluate("value => new Date(value).toISOString()", typed)
    records, detail = _api_list(s, resource)
    stored = ""
    for record in records or []:
        value = record.get(field.name)
        if _same_instant(str(value), expected_instant):
            stored = str(value)
            break
    s.check(
        group,
        f"{resource.name}.{field.name} is stored as the same instant",
        bool(stored),
        expected_instant,
        stored or detail or "no stored record matches that instant",
        page_label=f"{resource.name} page",
        backend=f"GET /api/{resource.api_path}/ -> {field.name}={stored or '(none)'}",
    )


def _same_instant(stored, expected):
    if not stored:
        return False
    try:
        from datetime import datetime, timezone

        parsed = datetime.fromisoformat(stored.replace("Z", "+00:00"))
        wanted = datetime.fromisoformat(expected.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) == wanted.astimezone(timezone.utc)
    except ValueError:
        return False


def datetime_timezone(s):
    """Same flow in a +03:30 browser: display and stored instant must agree."""
    group = "E. date and time / timezone"
    resource = resource_with(s.contract, lambda item: any(f.type == "datetime" for f in item.fields))
    if not resource:
        s.skip(group, "the typed time survives a non-UTC browser", "this domain has no datetime field")
        return
    field = next(f for f in resource.fields if f.type == "datetime")
    zone = s.page.evaluate("Intl.DateTimeFormat().resolvedOptions().timeZone")
    s.check(
        group,
        "the browser runs in the requested non-UTC timezone",
        zone == TIMEZONE,
        TIMEZONE,
        zone,
        page_label="/",
    )
    _datetime_flow(s, group, resource, field, "2024-07-15T21:45", "the typed time survives a non-UTC browser")


# ------------------------------------------------------------------ reliability
def reliability(s):
    group = "F. reliability"
    resource = crud_resource(s.contract)
    field = marker_field(resource)
    if field is None:
        s.skip(group, "invalid input, duplicate submit, slow and failed requests", "no text field to identify a record")
        return
    s.activate(resource)

    # Invalid input: an empty required field must be rejected in the form.
    before = s.items(resource).count()
    s.submit_create(resource)
    errors = s.section(resource).locator("p.field__error").all_inner_texts()
    time.sleep(0.6)
    s.check(
        group,
        "invalid form input is rejected before the request",
        any("required" in text.lower() for text in errors) and s.items(resource).count() == before,
        "a field error and no new record",
        f"errors={errors}, count {before} -> {s.items(resource).count()}",
        page_label=f"{resource.name} page",
        control=field.name,
        action="submit the form with a required field empty",
    )

    # Rapid repeated submission: the synchronous lock must allow exactly one.
    marker = f"F19 Rapid {int(time.time()) % 100000}"
    s.activate(resource)
    fill_required(s, resource, marker=marker)
    before = s.items(resource).count()
    s.page.route(
        "**/api/**",
        lambda route: (time.sleep(0.5), route.continue_()) if route.request.method == "POST" else route.continue_(),
    )
    button = s.section(resource).locator("form.item-form button[type=submit]")
    button.click()
    try:
        button.click(timeout=1500)
    except Exception:  # noqa: BLE001 - the button is expected to be disabled
        pass
    s.page.unroute("**/api/**")
    s.wait_for_items(resource, before + 1, timeout=20)
    time.sleep(1.0)
    count = s.items(resource).count()
    s.check(
        group,
        "a rapid double submit stores one record",
        count == before + 1,
        f"{before + 1} records",
        count,
        page_label=f"{resource.name} page",
        action="click submit twice while the first request is in flight",
    )

    # Slow response: the list must report loading, not a false empty list.
    s.clear_events()
    s.page.route(
        "**/api/**",
        lambda route: (time.sleep(1.2), route.continue_())
        if route.request.method == "GET"
        else route.continue_(),
    )
    s.page.reload(wait_until="domcontentloaded")
    loading_seen = False
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline and not loading_seen:
        loading_seen = s.page.locator("p[role='status']").count() > 0
        time.sleep(0.05)
    s.page.unroute("**/api/**")
    s.page.wait_for_selector(".app")
    s.check(
        group,
        "a slow response shows a loading state",
        loading_seen,
        "a role=status loading message while the request is in flight",
        "loading state was never rendered" if not loading_seen else "loading state rendered",
        page_label="/",
        action="delay every list request by 1.2s and reload",
    )

    # Backend unavailable: the app must say so, and recover afterwards.
    s.clear_events()
    s.page.route("**/api/**", lambda route: route.abort())
    s.page.reload(wait_until="domcontentloaded")
    try:
        s.page.wait_for_selector("[role='alert']", timeout=12000)
        alert_text = s.page.locator("[role='alert']").first.inner_text().strip()
    except Exception:  # noqa: BLE001
        alert_text = ""
    s.check(
        group,
        "an unavailable backend is reported",
        bool(alert_text),
        "a visible alert explaining the failure",
        alert_text or "no alert rendered",
        page_label="/",
        action="abort every /api request and reload",
    )
    s.page.unroute("**/api/**")
    s.page.reload(wait_until="domcontentloaded")
    s.activate(resource)
    settled = _wait_for_settled(s, resource, timeout=12)
    items_after = s.items(resource).count()
    alerts_now = s.page.locator(".app [role='alert']").count()
    s.check(
        group,
        "the app recovers after the backend returns",
        settled and items_after > 0,
        "records are listed again",
        f"{items_after} items, settled={settled}, {alerts_now} alert(s)",
        page_label=f"{resource.name} page",
        action="restore the API and reload",
    )

    # Large collection: the pager must reach every record.
    _pagination(s, group, resource)


def _pagination(s, group, resource):
    from f19_browser.api import Api

    api = Api(s.result.servers["api_url"])
    total = 55
    payload_for = _fixture_payload(s, resource)
    created, errors = api.seed(resource, total, payload_for)
    s.goto("/")
    s.activate(resource)
    s.wait_for_items(resource, 50, timeout=20)
    count = s.items(resource).count()
    pager = s.section(resource).locator("nav.pager")
    s.check(
        group,
        "a large collection is paginated",
        count == 50 and pager.count() > 0,
        "50 rows on the first page plus a pager",
        f"{count} rows, pager={pager.count()}, seeded={len(created)}, errors={errors[:2]}",
        page_label=f"{resource.name} page",
        action=f"seed {total} records through the API, then load the page",
        backend=f"seeded {len(created)}/{total} records via POST /api/{resource.api_path}/",
    )
    if pager.count() == 0:
        s.skip(group, "the pager reaches the remaining records", "no pager was rendered")
        return
    try:
        pager.locator("button:has-text('Next')").click()
        time.sleep(0.4)
        second_page = s.items(resource).count()
        status = pager.locator("span.pager__status").inner_text()
    except Exception as failure:  # noqa: BLE001
        second_page, status = 0, f"{type(failure).__name__}: {failure}"
    s.check(
        group,
        "the pager reaches the remaining records",
        second_page > 0 and "2" in status,
        f"{total - 50} records on page 2",
        f"{second_page} rows, status={status!r}",
        page_label=f"{resource.name} page",
        action="click Next in the pager",
    )


def _fixture_payload(s, resource):
    """A payload factory for seeding, filling required fields only."""

    def payload_for(index):
        payload = {}
        for field in resource.fields:
            if not field.required:
                continue
            if field.relation == "fk":
                related = s.contract.get(field.related_to)
                records, _ = _api_list(s, related) if related else ([], "")
                payload[field.name] = records[0]["id"] if records else None
            elif field.relation == "m2m":
                payload[field.name] = []
            elif field.choices:
                payload[field.name] = field.choices[0]
            elif field.type == "int":
                payload[field.name] = index + 1
            elif field.type in {"decimal", "float"}:
                payload[field.name] = "10.00"
            elif field.type == "bool":
                payload[field.name] = True
            elif field.type == "date":
                payload[field.name] = "2024-05-06"
            elif field.type == "datetime":
                payload[field.name] = "2024-05-06T09:30:00Z"
            else:
                payload[field.name] = f"F19 Fixture {index + 1}"
        return payload

    return payload_for


# ------------------------------------------------------------------ responsive
def responsive(s):
    group = "G. responsive behaviour"
    resource = s.contract.resources[0]
    for label, viewport in (("desktop", {"width": 1280, "height": 900}), ("mobile", {"width": 390, "height": 844})):
        s.page.set_viewport_size(viewport)
        s.goto("/")
        ok, detail = s.activate(resource)
        overflow = s.overflow()
        tolerance = 2
        s.check(
            group,
            f"{label} viewport has no horizontal overflow",
            overflow["scroll"] <= overflow["client"] + tolerance,
            "the document does not scroll sideways",
            f"scrollWidth={overflow['scroll']} clientWidth={overflow['client']} ({detail})",
            page_label="/",
            action=f"resize to {viewport['width']}x{viewport['height']}",
        )
        form = s.section(resource).locator("form.item-form")
        field = resource.fields[0]
        visible = form.count() > 0 and s.control(field, f"{resource.name}-new").first.is_visible()
        s.check(
            group,
            f"{label} viewport keeps the form usable",
            visible,
            "the create form and its first control are visible",
            "visible" if visible else "the form or control is hidden",
            page_label=f"{resource.name} page",
            control=field.name,
        )
        if s.tabs():
            reachable = s.page.locator(NAV_BUTTONS).first.is_visible()
            s.check(
                group,
                f"{label} viewport keeps navigation reachable",
                reachable,
                "the navigation controls are visible",
                "visible" if reachable else "hidden",
                page_label="/",
            )
    s.page.set_viewport_size({"width": 1280, "height": 900})
