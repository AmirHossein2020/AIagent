"""B2.4 scenario definitions: controlled fixtures, owner facts and observations.

Four scenarios need a backend. Each fixture is crawled live (normal inspector,
test-only loopback policy), then the owner declares the product decisions the
inspector may not invent (access, ownership, lifecycle) and a completed
observation is recorded for every write the fixture really performed.

Nothing here is a recorded plan: the resource, fields and page structure come from
the fixture HTML through Phase 1-4, exactly as a public URL would.
"""

import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from fullstack import contract as C
from fullstack import operations as O

SITE = "https://fixture.invalid"
OWNER = "owner@b24.test"

SCENARIOS = {
    "commerce": {
        "title": "Lantern Goods",
        "description": "A small shop that records customer orders.",
        "resource": "order",
        "plural": "orders",
        "plural_title": "Orders",
        "listing_detail": "available",
        "fields": [
            {"name": "product", "label": "Product", "type": "text", "required": True},
            {"name": "quantity", "label": "Quantity", "type": "number", "required": True},
        ],
        "access": {
            "read": "authenticated",
            "create": "authenticated",
            "update": "owner",
            "delete": "none",
            "transition": "staff",
        },
        "ownership": {"kind": "tenant_owner", "field": "owner", "tenant_field": "tenant"},
        "states": ["pending", "confirmed"],
        "initial": "pending",
        "transitions": [{"name": "confirm", "from": "pending", "to": "confirmed", "actor": "staff"}],
        "operations": ["read", "create", "update", "transition"],
        "label": "Order",
    },
    "booking": {
        "title": "Harbour Rooms",
        "description": "A room booking desk for a small guest house.",
        "resource": "booking",
        "plural": "bookings",
        "plural_title": "Bookings",
        "listing_detail": "requested",
        "fields": [
            {"name": "service", "label": "Service", "type": "text", "required": True},
            {"name": "date", "label": "Date", "type": "date", "required": True},
        ],
        "access": {
            "read": "authenticated",
            "create": "authenticated",
            "update": "owner",
            "delete": "none",
            # The fixture's cancel action is performed by staff, so the access
            # model and the workflow actor must agree; declaring "owner" here
            # made the generated transition unreachable for its own actor.
            "transition": "staff",
        },
        "ownership": {"kind": "tenant_owner", "field": "owner", "tenant_field": "tenant"},
        "states": ["requested", "cancelled"],
        "initial": "requested",
        "transitions": [{"name": "cancel", "from": "requested", "to": "cancelled", "actor": "authenticated"}],
        "operations": ["read", "create", "update", "transition"],
        "label": "Booking",
    },
    "admin": {
        "title": "Northwind Operations",
        "description": "An internal operations dashboard for team records.",
        "resource": "member",
        "plural": "members",
        "plural_title": "Members",
        "listing_detail": "active",
        "dashboard": True,
        "fields": [
            {"name": "name", "label": "Name", "type": "text", "required": True},
            {"name": "title", "label": "Title", "type": "text", "required": False},
        ],
        "access": {
            "read": "staff",
            "create": "staff",
            "update": "staff",
            "delete": "none",
            "transition": "none",
        },
        "ownership": {"kind": "tenant", "field": "", "tenant_field": "tenant"},
        "states": [],
        "initial": "",
        "transitions": [],
        "operations": ["read", "create", "update"],
        "label": "Member",
    },
    "social": {
        "title": "Common Room",
        "description": "A public reading room where members publish short posts.",
        "resource": "post",
        "plural": "posts",
        "plural_title": "Posts",
        "listing_detail": "published",
        "tenant_scoped": False,
        "fields": [
            {"name": "title", "label": "Title", "type": "text", "required": True},
            {"name": "body", "label": "Body", "type": "text", "required": False},
        ],
        "access": {
            "read": "public",
            "create": "authenticated",
            "update": "owner",
            "delete": "none",
            "transition": "none",
        },
        "ownership": {"kind": "owner", "field": "owner", "tenant_field": ""},
        "states": [],
        "initial": "",
        "transitions": [],
        "operations": ["read", "create", "update"],
        "label": "Post",
    },
}


def _added_field(name, field_type, required=False):
    return {
        "name": name,
        "type": field_type,
        "required": required,
        "provenance": {
            "basis": "inferred",
            "confidence": 0.9,
            "note": "an essential product requirement declared by the owner; no page shows this column",
        },
    }


def facts(scenario):
    resource = scenario["resource"]
    additions = []
    if scenario["states"]:
        additions.append(_added_field("status", "str", required=True))
    if scenario["ownership"]["kind"] in ("owner", "tenant_owner"):
        additions.append(_added_field("owner", "int", required=True))
    if scenario["ownership"]["kind"] in ("tenant", "tenant_owner"):
        additions.append(_added_field("tenant", "int", required=True))
    natural_key = []
    if scenario["ownership"]["kind"] in ("tenant", "tenant_owner"):
        natural_key.append("tenant")
    natural_key.append(scenario["fields"][0]["name"])

    document = {
        "facts_version": "1.0",
        "resources": {
            resource: {
                "access": dict(scenario["access"]),
                "ownership": dict(scenario["ownership"]),
                "identity": {"label": scenario["label"], "natural_key": natural_key},
                "fields": additions,
            }
        },
        "project": {"django_project": scenario["resource"] + "_desk", "apps": [resource]},
    }
    if scenario["states"]:
        document["resources"][resource]["lifecycle"] = {
            "status_states": list(scenario["states"]),
            "initial": scenario["initial"],
        }
    if scenario["transitions"]:
        document["workflows"] = [
            {
                "id": "wf." + scenario["resource"],
                "name": "{} lifecycle".format(scenario["label"]),
                "resource": resource,
                "actor": "editor",
                "trigger": "manual",
                "required_approval_types": ["workflow"],
                "preconditions": [],
                "transitions": [
                    {
                        "name": transition["name"],
                        "from": transition["from"],
                        "to": transition["to"],
                        "guard": "",
                        "effects": ["update_status"],
                        "idempotency": False,
                        "irreversible": True,
                        "defaulted": False,
                    }
                    for transition in scenario["transitions"]
                ],
                "invariants": [],
            }
        ]
        document["roles"] = [
            {
                "id": "editor",
                "name": "Editor",
                "anonymous": False,
                "principal": "staff",
                "grants": [
                    {"resource": resource, "operations": ["read", "transition"], "scope": "all"}
                ],
            }
        ]
    return document


class Client:
    """A tiny HTTP client for the fixture, recording every response it sees."""

    def __init__(self, base_url):
        self.base_url = base_url
        self.cookie = ""
        self.calls = []

    def request(self, method, path, body=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(self.base_url + path, data=data, method=method)
        if body is not None:
            request.add_header("Content-Type", "application/json")
        if self.cookie:
            request.add_header("Cookie", self.cookie)
        try:
            response = urllib.request.urlopen(request, timeout=10)
            status, raw, headers = response.status, response.read().decode("utf-8"), response.headers
        except urllib.error.HTTPError as error:
            status, raw, headers = error.code, error.read().decode("utf-8"), error.headers
        try:
            parsed = json.loads(raw) if raw else None
        except ValueError:
            parsed = raw
        set_cookie = headers.get("Set-Cookie") if headers else None
        if set_cookie:
            self.cookie = set_cookie.split(";")[0]
        self.calls.append({"method": method, "path": path, "status": status})
        return status, parsed

    def login(self, username, password):
        status, payload = self.request("POST", "/api/login/", {"username": username, "password": password})
        assert status == 200, (status, payload)
        return payload["user"]


def _observation(verb, status, effect, *, origin, method, path, auth, identifier="", workflow=None, fields=None, limitations=None):
    return {
        "operation_id": None,
        "workflow": workflow,
        "observation": {
            "mode": "fixture",
            "origin": origin,
            "started_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "request": {"method": method, "path": path, "fields": fields or []},
            "response": {"status": status, "location": "", "excerpt": ""},
            "expected_effects": [effect] if effect else [],
            "observed_effects": (
                [{"kind": effect, "path": path, "identifier": str(identifier), "detail": "B2.4 fixture"}]
                if effect
                else []
            ),
            "auth_required": auth,
            "confidence": 0.95,
            "validation": {"status": status, "errors": []},
            "idempotency": {"tested": False, "second_effect": "unknown"},
            "reversal": {"performed": False, "result": "not_applicable"},
            "limitations": list(limitations or []),
        },
    }


def exercise(scenario, site, log=lambda message: None):
    """Exercise every declared operation against the running fixture."""
    resource = scenario["resource"]
    base = "/api/{}/".format(scenario["plural"])
    alice = Client(site.base_url)
    alice.login("alice", "alice-pw")
    entries = []
    first_field = scenario["fields"][0]

    status, listing = alice.request("GET", base)
    assert status == 200, (status, listing)
    entries.append(
        _observation("read", status, "", origin=site.base_url, method="GET", path=base, auth="required")
    )

    payload = {first_field["name"]: "Sample {}".format(scenario["label"])}
    if len(scenario["fields"]) > 1:
        second = scenario["fields"][1]
        payload[second["name"]] = 2 if second["type"] == "int" else (
            "2026-12-20" if second["type"] == "date" else "Details"
        )
    status, created = alice.request("POST", base, payload)
    assert status == 201, (status, created)
    identifier = created["id"]
    entries.append(
        _observation(
            "create",
            status,
            "create_record",
            origin=site.base_url,
            method="POST",
            path=base,
            auth="required",
            identifier=identifier,
            fields=[field["name"] for field in scenario["fields"]],
        )
    )

    if "update" in scenario["operations"]:
        update_value = {"str": "Updated " + scenario["label"], "text": "Updated body", "int": 3, "date": "2026-12-21"}[
            first_field["type"]
        ]
        status, updated = alice.request("PATCH", "{}{}/".format(base, identifier), {first_field["name"]: update_value})
        assert status == 200, (status, updated)
        entries.append(
            _observation(
                "update",
                status,
                "update_status",
                origin=site.base_url,
                method="PATCH",
                path="{}{}/".format(base, identifier),
                auth="required",
                identifier=identifier,
                fields=[first_field["name"]],
            )
        )

    if "transition" in scenario["operations"]:
        transition = scenario["transitions"][0]
        path = "{}{}/transitions/{}/".format(base, identifier, transition["name"])
        status, moved = alice.request("POST", path, {})
        assert status == 200, (status, moved)
        entries.append(
            _observation(
                "transition",
                status,
                "update_status",
                origin=site.base_url,
                method="POST",
                path=path,
                auth="staff" if transition["actor"] == "staff" else "required",
                identifier=identifier,
                workflow={
                    "workflow_id": "wf." + scenario["resource"],
                    "transition": transition["name"],
                    "from": transition["from"],
                    "to": transition["to"],
                },
            )
        )

    for entry in entries:
        entry["operation_id"] = "{}.{}".format(resource, _verb_of(entry))
    return entries


def _verb_of(entry):
    workflow = entry.get("workflow")
    if workflow:
        return "transition"
    request = entry["observation"]["request"]
    return {"GET": "read", "POST": "create", "PATCH": "update", "DELETE": "delete"}[request["method"]]


def approvals_for(contract, evidence):
    pins = {
        record["operation_id"]: record["record_sha256"]
        for record in evidence["records"]
        if record.get("status") == O.CONFIRMED
    }
    sections = C.section_hashes(contract)

    def record(kind, approval_id, **extra):
        entry = {
            "approval_version": "2.1",
            "approval_id": approval_id,
            "type": kind,
            "statement": "Approved exactly as described in this record (B2.4 test owner).",
            "scope": "the controlled B2.4 fixture contract",
            "site": contract["identity"]["origin"],
            "approved_by": OWNER,
            "approved_at": "2026-12-02T12:00:00+00:00",
            "explicit_approval": True,
            "plan_sha256": contract["identity"]["plan_sha256"],
            "payload_sha256": C.payload_hash(contract),
            "subject_hashes": {},
            "capability_ids": [],
            "resource_ids": [],
            "workflow_ids": [],
            "field_paths": [],
            "operation_ids": [],
            "operation_confirmations": {},
        }
        entry.update(extra)
        return entry

    entries = [
        record("architecture", "apr-b24-architecture"),
        record(
            "authentication",
            "apr-b24-authentication",
            subject_hashes={"access_sha256": sections["access_sha256"]},
        ),
        record(
            "schema",
            "apr-b24-schema",
            resource_ids=[resource["id"] for resource in contract["resources"]],
            operation_ids=sorted(pins),
            operation_confirmations=pins,
            subject_hashes={"schema_sha256": sections["schema_sha256"]},
        ),
    ]
    if contract.get("workflows"):
        entries.append(
            record(
                "workflow",
                "apr-b24-workflow",
                workflow_ids=[workflow["id"] for workflow in contract["workflows"]],
                subject_hashes={"workflow_sha256": sections["workflow_sha256"]},
            )
        )
    return entries


def write_json(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


__all__ = ["OWNER", "SCENARIOS", "SITE", "Client", "approvals_for", "exercise", "facts"]
