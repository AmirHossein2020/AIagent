"""Business-rule checks against a generated project's real API.

Uses Django + DRF's APIClient on an isolated temporary SQLite database: no
server, no network, and the generated project's own files (not modified).

Usage: python audit/business_rules.py <scenario-id> <project-root> [--json out]
"""

import json
import os
import sys
import tempfile
from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from pathlib import Path

# The repository root is deliberately NOT added to sys.path: its config.py
# would shadow the generated project's namespace package `config`.


def setup(backend, db_path):
    sys.path.insert(0, str(backend))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django

    django.setup()


def sample_value(field):
    from django.db import models

    if isinstance(field, models.DecimalField):
        return Decimal("1.00")
    if isinstance(field, models.IntegerField):
        return 1
    if isinstance(field, models.BooleanField):
        return True
    if isinstance(field, models.DateTimeField):
        return datetime(2026, 1, 1, 9, 0, tzinfo=dt_timezone.utc)
    if isinstance(field, models.DateField):
        return date(2026, 1, 1)
    if isinstance(field, models.FloatField):
        return 1.5
    return "Audit value"


def build(model, overrides=None, depth=0):
    """Create one instance, filling every mandatory field."""
    values = {}
    for field in model._meta.concrete_fields:
        if field.name in (overrides or {}):
            continue
        if field.primary_key or getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False):
            continue
        if field.has_default():
            continue
        if getattr(field, "is_relation", False):
            if depth < 2:
                values[field.name] = build(field.related_model, depth=depth + 1)
            continue
        if field.null or field.blank:
            continue
        values[field.name] = sample_value(field)
    values.update(overrides or {})
    return model.objects.create(**values)


def payload(model, overrides=None, skip=()):
    """JSON-safe payload of writable fields."""
    from django.db import models

    data = {}
    for field in model._meta.concrete_fields:
        if field.primary_key or field.name in skip:
            continue
        if getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False):
            continue
        if field.name in (overrides or {}):
            continue
        if getattr(field, "is_relation", False):
            continue
        if field.choices:
            data[field.name] = next(iter(field.choices))[0]
        elif isinstance(field, models.DecimalField):
            data[field.name] = "1.00"
        elif isinstance(field, (models.IntegerField, models.BooleanField)):
            data[field.name] = sample_value(field) if not isinstance(field, models.BooleanField) else True
        elif isinstance(field, models.DateTimeField):
            data[field.name] = "2026-01-01T09:00:00Z"
        elif isinstance(field, models.DateField):
            data[field.name] = "2026-01-01"
        elif isinstance(field, models.FloatField):
            data[field.name] = 1.5
        else:
            data[field.name] = "Audit value"
    data.update(overrides or {})
    return data


def first_field(model, kind, exclude=()):
    from django.db import models

    mapping = {
        "decimal": models.DecimalField,
        "datetime": models.DateTimeField,
        "date": models.DateField,
        "int": models.IntegerField,
        "bool": models.BooleanField,
        "choice": None,
    }
    for field in model._meta.concrete_fields:
        if field.name in exclude or getattr(field, "is_relation", False):
            continue
        if kind == "choice":
            if field.choices:
                return field
        elif isinstance(field, mapping[kind]):
            if isinstance(field, models.AutoField):
                continue
            if isinstance(field, models.BooleanField) and kind == "int":
                continue
            return field
    return None


def api():
    from rest_framework.test import APIClient

    return APIClient()


def _model(apps, *hints):
    """Find a model by app label or model-name substring (LLM naming varies)."""
    wanted = [hint.lower() for hint in hints]
    for model in apps.get_models():
        names = {model._meta.app_label.lower(), model._meta.model_name.lower()}
        if any(any(hint in name for name in names) for hint in wanted):
            return model
    return None


def api_paths(project_root):
    import re as _re

    source = (Path(project_root) / "backend" / "config" / "urls.py").read_text(
        encoding="utf-8", errors="ignore"
    )
    return {
        app: path for path, app in _re.findall(r"path\(\s*[\"']api/([^\"']+)/[\"']\s*,\s*include\(\s*[\"']apps\.([A-Za-z0-9_]+)\.urls", source)
    }


def check(client, apps, scenario, prefix=None):
    prefix = prefix or {}
    results = []

    def add(rule, classification, status, detail):
        results.append(
            {
                "rule": rule,
                "classification": classification,
                "status": status,
                "detail": detail,
            }
        )

    if scenario == "expense":
        expense = _model(apps, "expense")
        if expense is None:
            add("decimal_precision", "required", "NOT_APPLICABLE", "no expense model")
            return results
        amount = first_field(expense, "decimal")
        if amount is None:
            add("decimal_precision", "required", "NOT_APPLICABLE", "no decimal field")
            return results
        data = payload(expense, overrides={amount.name: "1234567.89"})
        data.update(_fk_ids(expense))
        status, body = _post(client, _base(prefix, expense), data)
        if status != 201:
            add("decimal_precision", "required", "FAIL", f"POST -> {status}: {body}")
            return results
        exact = str(body.get(amount.name)) == "1234567.89"
        add(
            "decimal_precision",
            "required",
            "PASS" if exact else "FAIL",
            f"amount returned as {body.get(amount.name)!r}",
        )
        detail_status, detail = _patch(client, f"{_base(prefix, expense)}{body['id']}/", {amount.name: "0.30"})
        if detail_status != 200:
            add("decimal_round_trip", "required", "FAIL", f"PATCH -> {detail_status}: {detail}")
        else:
            from decimal import Decimal as D

            stored = expense.objects.get(pk=body["id"]).__dict__[amount.name]
            add(
                "decimal_round_trip",
                "required",
                "PASS" if stored == D("0.30") and str(detail.get(amount.name)) == "0.30" else "FAIL",
                f"stored {stored!r}, returned {detail.get(amount.name)!r}",
            )
        return results

    if scenario == "appointment":
        appointment = _model(apps, "appointment", "booking")
        if appointment is None:
            add("appointment_time_order", "reasonably implied", "NOT_APPLICABLE", "no appointment app")
            return results
        start = first_field(appointment, "datetime")
        ends = first_field(appointment, "datetime", exclude=(start.name if start else "",))
        if not start or not ends:
            add("appointment_time_order", "reasonably implied", "NOT_APPLICABLE", "no two datetime fields")
            return results
        data = payload(appointment)
        data.update(_fk_ids(appointment))
        data[start.name] = "2026-02-01T10:00:00Z"
        data[ends.name] = "2026-02-01T11:00:00Z"
        baseline, baseline_body = _post(client, _base(prefix, appointment), data)
        if baseline == 201:
            add("baseline appointment create", "harness prerequisite", "PASS", "valid POST -> 201")
        if baseline != 201:
            add(
                "baseline appointment create",
                "harness prerequisite",
                "BLOCKED",
                f"valid POST -> {baseline}: {baseline_body}",
            )
            return results
        data[start.name] = "2026-02-01T11:00:00Z"
        data[ends.name] = "2026-02-01T10:00:00Z"
        status, body = _post(client, _base(prefix, appointment), data)
        add(
            "ends_at_after_starts_at",
            "reasonably implied",
            "PASS" if status == 400 else "FAIL",
            f"POST reversed window -> {status}",
        )
        return results

    if scenario == "library":
        loan = _model(apps, "loan", "borrow", "lending")
        if loan is None:
            add("returned_loan_state", "reasonably implied", "NOT_APPLICABLE", "no loan app")
            return results
        returned = next(
            (f for f in loan._meta.concrete_fields if any(k in f.name for k in ("returned", "return"))),
            None,
        )
        active = next((f for f in loan._meta.concrete_fields if "active" in f.name), None)
        if returned is None:
            add("returned_loan_state", "reasonably implied", "NOT_APPLICABLE", "no returned field")
        elif active is None:
            add(
                "returned_loan_state",
                "reasonably implied",
                "PASS",
                "state is represented by the returned timestamp only (no contradictory flag)",
            )
        book = _model(apps, "book")
        author = _model(apps, "author", "writer")
        if book is not None and author is not None:
            m2m = next(iter(book._meta.many_to_many), None)
            if m2m is not None:
                first = build(author)
                second = build(author)
                data = payload(book, overrides={m2m.name: [first.pk]})
                status, body = _post(client, _base(prefix, book), data)
                if status != 201:
                    add("m2m_create", "required", "FAIL", f"POST -> {status}: {body}")
                else:
                    add(
                        "m2m_create",
                        "required",
                        "PASS" if body.get(m2m.name) == [first.pk] else "FAIL",
                        f"{m2m.name}={body.get(m2m.name)!r}",
                    )
                    status, patched = _patch(
                        client, f"{_base(prefix, book)}{body['id']}/", {m2m.name: [first.pk, second.pk]}
                    )
                    add(
                        "m2m_update",
                        "required",
                        "PASS" if status == 200 and sorted(patched.get(m2m.name) or []) == sorted([first.pk, second.pk]) else "FAIL",
                        f"PATCH -> {status}: {patched.get(m2m.name)!r}",
                    )
        else:
            instance = build(loan, overrides={returned.name: datetime(2026, 3, 1, tzinfo=dt_timezone.utc)})
            instance.refresh_from_db()
            value = getattr(instance, active.name)
            add(
                "returned_loan_state",
                "reasonably implied",
                "PASS" if value is False else "FAIL",
                f"{active.name}={value!r} with returned timestamp set",
            )
        return results

    if scenario == "project":
        task = _model(apps, "task")
        if task is None:
            add("choice_validation", "required", "NOT_APPLICABLE", "no task app")
            return results
        choice = first_field(task, "choice")
        if choice is None:
            add("choice_validation", "required", "NOT_APPLICABLE", "task has no choice field")
            return results
        data = payload(task)
        data.update(_fk_ids(task))
        valid = next(iter(choice.choices))[0] if choice.choices else None
        if valid is None:
            add("choice_validation", "required", "NOT_APPLICABLE", "empty choices")
            return results
        data[choice.name] = valid
        baseline, baseline_body = _post(client, _base(prefix, task), data)
        if baseline == 201:
            add(f"baseline {choice.name} create", "harness prerequisite", "PASS", f"POST -> 201 with {valid!r}")
        if baseline != 201:
            add(
                "baseline task create",
                "harness prerequisite",
                "BLOCKED",
                f"valid POST -> {baseline}: {baseline_body}",
            )
            return results
        add(f"valid {choice.name} accepted", "required", "PASS", f"POST -> 201 with {valid!r}")
        data[choice.name] = "definitely-not-allowed"
        status, body = _post(client, _base(prefix, task), data)
        add(
            f"invalid {choice.name} rejected",
            "required",
            "PASS" if status == 400 else "FAIL",
            f"POST {choice.name}='definitely-not-allowed' -> {status}",
        )
        return results

    if scenario == "learning":
        enrollment = _model(apps, "enrollment", "enrolment")
        if enrollment is None:
            add("enrollment_status_choice", "required", "NOT_APPLICABLE", "no enrollment app")
            return results
        choice = first_field(enrollment, "choice")
        if choice is None:
            add("enrollment_status_choice", "required", "NOT_APPLICABLE", "no choice field")
            return results
        data = payload(enrollment)
        data.update(_fk_ids(enrollment))
        valid = next(iter(choice.choices))[0] if choice.choices else None
        if valid is None:
            add("enrollment_status_choice", "required", "NOT_APPLICABLE", "empty choices")
            return results
        data[choice.name] = valid
        baseline, baseline_body = _post(client, _base(prefix, enrollment), data)
        if baseline == 201:
            add(f"baseline {choice.name} create", "harness prerequisite", "PASS", f"POST -> 201 with {valid!r}")
        if baseline != 201:
            add(
                "baseline enrollment create",
                "harness prerequisite",
                "BLOCKED",
                f"valid POST -> {baseline}: {baseline_body}",
            )
            return results
        data[choice.name] = "not-a-real-status"
        status, body = _post(client, _base(prefix, enrollment), data)
        add(
            f"invalid {choice.name} rejected",
            "required",
            "PASS" if status == 400 else "FAIL",
            f"POST -> {status}",
        )
        return results

    if scenario == "restaurant":
        item = _model(apps, "orderitem", "order_item", "lineitem")
        order = _model(apps, "order")
        if item is None or order is None:
            add("line_total", "reasonably implied", "NOT_APPLICABLE", "no order_item app")
            return results
        unit = next((f for f in item._meta.concrete_fields if "price" in f.name), None)
        quantity = first_field(item, "int")
        total = next(
            (f for f in order._meta.concrete_fields if any(k in f.name for k in ("total", "amount"))),
            None,
        )
        if not unit or not quantity:
            add("line_total", "reasonably implied", "NOT_APPLICABLE", "no unit price or quantity")
            return results
        data = payload(item, overrides={unit.name: "2.50", quantity.name: 3})
        data.update(_fk_ids(item))
        status, body = _post(client, _base(prefix, item), data)
        if status != 201:
            add("unit_price_decimal", "required", "FAIL", f"POST -> {status}: {body}")
            return results
        add(
            "unit_price_decimal",
            "required",
            "PASS" if str(body.get(unit.name)) == "2.50" else "FAIL",
            f"unit price returned as {body.get(unit.name)!r}",
        )
        if total is None:
            add(
                "order_total",
                "reasonably implied if a total is exposed",
                "NOT_APPLICABLE",
                "Order exposes no total field; the request did not ask for totals",
            )
        else:
            order_id = body.get(_fk_name(item, order))
            _, order_body = _get(client, f"{_base(prefix, order)}{order_id}/")
            add(
                "order_total",
                "reasonably implied if a total is exposed",
                "PASS" if order_body.get(total.name) not in (None, "0.00", 0) else "FAIL",
                f"{total.name}={order_body.get(total.name)!r} for 3 x 2.50",
            )
        return results

    return results


def _has_app(apps, label):
    return any(model._meta.app_label == label for model in apps.get_models())


def _base(prefix, model):
    app = model._meta.app_label
    path = prefix.get(app) or (app if app.endswith("s") else app + "s")
    return f"/api/{path}/"


def _fk_name(model, target_model):
    for field in model._meta.concrete_fields:
        if getattr(field, "is_relation", False) and field.related_model is target_model:
            return field.name
    return ""


def _fk_ids(model):
    values = {}
    for field in model._meta.concrete_fields:
        if not getattr(field, "is_relation", False):
            continue
        if field.many_to_many:
            continue
        try:
            values[field.name] = build(field.related_model, depth=1).pk
        except Exception:  # noqa: BLE001 - a missing parent is reported by the rule
            continue
    return values


def _post(client, path, data):
    response = client.post(path, data, format="json")
    return response.status_code, _json(response)


def _patch(client, path, data):
    response = client.patch(path, data, format="json")
    return response.status_code, _json(response)


def _get(client, path):
    response = client.get(path)
    return response.status_code, _json(response)


def _json(response):
    try:
        return response.json()
    except Exception:  # noqa: BLE001
        return {}


def main(argv):
    scenario, project = argv[1], argv[2]
    backend = Path(project) / "backend"
    with tempfile.TemporaryDirectory() as directory:
        db_path = Path(directory) / "audit.sqlite3"
        setup(backend, db_path)
        from django.conf import settings
        from django.core.management import call_command
        from django.test.utils import override_settings

        databases = {**settings.DATABASES}
        databases["default"] = {**databases["default"], "NAME": str(db_path)}
        with override_settings(DATABASES=databases, ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"]):
            call_command("migrate", verbosity=0, interactive=False)
            from django.apps import apps

            results = check(api(), apps, scenario, api_paths(project))
    for item in results:
        print(f"[{item['status']}] {item['rule']} ({item['classification']}): {item['detail']}")
    if "--json" in argv:
        target = Path(argv[argv.index("--json") + 1])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps({"scenario": scenario, "project": project, "rules": results}, indent=2),
            encoding="utf-8",
        )
    return 0 if all(item["status"] not in {"FAIL", "BLOCKED"} for item in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
