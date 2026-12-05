"""B2.4 controlled transactional fixture sites.

Each scenario (commerce, booking, admin dashboard, social) needs a running
application whose *behaviour* can be exercised: real sessions, a real SQLite
database, server-side ownership/tenant assignment, staff-only routes and a
``status`` lifecycle a client cannot set directly. A public website cannot be
written to, so these fixtures are the only honest way to observe a backend.

The fixture is crawled by the *normal* inspector through the test-only
``AddressPolicy`` switch in :mod:`b236_fixture_inspection`, so the plan, contract
and decision for a fixture come from fresh evidence exactly as they do for a public
URL. Nothing here is a recorded plan and nothing is hardcoded for a particular
website: the fixture's resource, fields, access rules and lifecycle are declared
per scenario in :mod:`b24_scenarios` and are what the contract is derived from.
"""

import json
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

USERS = {
    # username: (password, tenant, is_staff)
    "alice": ("alice-pw", 101, True),
    "bob": ("bob-pw", 202, True),
    "carol": ("carol-pw", 101, False),
}


def _home(scenario):
    links = [f'<a href="/{scenario["plural"]}/">All {scenario["plural"]}</a>']
    links.append(f'<a href="/{scenario["plural"]}/new/">New {scenario["resource"].replace("_", " ")}</a>')
    if scenario.get("dashboard"):
        links.append('<a href="/dashboard/">Dashboard</a>')
    return (
        "<!doctype html><html><head><title>{title}</title></head><body>"
        '<header><nav class="site">{links}</nav></header>'
        '<main><section class="hero"><h1>{title}</h1><p>{description}</p></section></main>'
        "</body></html>"
    ).format(title=scenario["title"], description=scenario["description"], links=" ".join(links))


def _listing(scenario):
    rows = "".join(
        "<li><span class=\"cell\">{name}</span> <span class=\"cell\">{detail}</span></li>".format(
            name=f"Sample {scenario['resource'].replace('_', ' ')} {index + 1}",
            detail=scenario.get("listing_detail", "in stock"),
        )
        for index in range(8)
    )
    return (
        "<!doctype html><html><head><title>{plural} | {title}</title></head><body>"
        '<header><nav class="site"><a href="/">Home</a>'
        '<a href="/{plural}/new/">New {resource}</a></nav></header>'
        '<main><h1>{plural_title}</h1>'
        '<ul class="{plural}">{rows}</ul></main>'
        "</body></html>"
    ).format(
        title=scenario["title"],
        plural=scenario["plural"],
        plural_title=scenario["plural_title"],
        resource=scenario["resource"].replace("_", " "),
        rows=rows,
    )


def _form(scenario):
    controls = []
    for field in scenario["fields"]:
        attributes = [f'name="{field["name"]}"']
        attributes.append(f'type="{field["type"]}"')
        if field.get("required"):
            attributes.append("required")
        if field["type"] == "number":
            attributes.append('step="1"')
        controls.append(
            "<label>{label} <input {attributes}></label>".format(
                label=field["label"], attributes=" ".join(attributes)
            )
        )
    return (
        "<!doctype html><html><head><title>New {resource} | {title}</title></head><body>"
        '<header><nav class="site"><a href="/">Home</a>'
        '<a href="/{plural}/">All {plural}</a></nav></header>'
        '<main><h1>New {resource}</h1>'
        '<form class="editor" action="/api/{plural}/" method="POST">{controls}'
        '<button type="submit">Create {resource}</button></form></main>'
        "</body></html>"
    ).format(
        title=scenario["title"],
        plural=scenario["plural"],
        resource=scenario["resource"].replace("_", " "),
        controls="".join(controls),
    )


def _dashboard(scenario):
    return (
        "<!doctype html><html><head><title>Dashboard | {title}</title></head><body>"
        '<header><nav class="site"><a href="/">Home</a>'
        '<a href="/{plural}/">All {plural}</a></nav></header>'
        '<main><h1>Dashboard</h1><table class="summary">'
        "<thead><tr><th>Metric</th><th>Value</th></tr></thead><tbody>"
        "<tr><td>{plural_title}</td><td>8</td></tr>"
        "<tr><td>Active today</td><td>3</td></tr>"
        "</tbody></table></main></body></html>"
    ).format(
        title=scenario["title"], plural=scenario["plural"], plural_title=scenario["plural_title"]
    )


def _login(scenario):
    return (
        "<!doctype html><html><head><title>Sign in | {title}</title></head><body>"
        '<main><h1>Sign in</h1>'
        '<form class="login" action="/api/login/" method="POST">'
        '<label>Username <input name="username" type="text" required></label>'
        '<label>Password <input name="password" type="password" required></label>'
        '<button type="submit">Sign in</button></form></main></body></html>'
    ).format(title=scenario["title"])


class FixtureSite:
    """One scenario's site plus its database. Start, exercise, stop."""

    def __init__(self, scenario, directory):
        self.scenario = scenario
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.database = self.directory / f"{scenario['resource']}.sqlite3"
        self.httpd = None
        self.thread = None
        self.base_url = ""
        self.sessions = {}
        self._lock = threading.Lock()
        self.pages = self._pages()

    # ---------------------------------------------------------------- pages
    def _pages(self):
        scenario = self.scenario
        pages = {
            "/": _home(scenario),
            f"/{scenario['plural']}/": _listing(scenario),
            f"/{scenario['plural']}/new/": _form(scenario),
            "/login/": _login(scenario),
        }
        if scenario.get("dashboard"):
            pages["/dashboard/"] = _dashboard(scenario)
        return pages

    # ------------------------------------------------------------- database
    def _connect(self):
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        return connection

    def _columns(self):
        columns = [(field["name"], field["type"]) for field in self.scenario["fields"]]
        columns += [("status", "str"), ("owner", "int"), ("tenant", "int")]
        return columns

    def migrate(self):
        connection = self._connect()
        try:
            with connection:
                column_sql = ", ".join(
                    f"{name} {'INTEGER' if field_type == 'int' else 'TEXT'}"
                    for name, field_type in self._columns()
                )
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    f"{column_sql})"
                )
        finally:
            connection.close()
        return self

    def query(self, sql, parameters=()):
        connection = self._connect()
        try:
            rows = connection.execute(sql, parameters).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def scalar(self, sql, parameters=()):
        rows = self.query(sql, parameters)
        return rows[0] if rows else None

    def execute(self, sql, parameters=()):
        connection = self._connect()
        try:
            with connection:
                cursor = connection.execute(sql, parameters)
                return cursor.lastrowid
        finally:
            connection.close()

    def reset(self):
        self.execute("DELETE FROM records")
        self.execute("DELETE FROM sqlite_sequence WHERE name = 'records'")

    # --------------------------------------------------------------- server
    def start(self):
        site = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format, *args):  # noqa: A002 - stdlib signature
                return

            def _send(self, status, body, content_type="application/json", headers=None):
                payload = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(payload)))
                for key, value in (headers or {}).items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(payload)

            def _body(self):
                length = int(self.headers.get("Content-Length") or 0)
                if not length:
                    return {}
                try:
                    return json.loads(self.rfile.read(length).decode("utf-8"))
                except ValueError:
                    return {}

            def _user(self):
                cookie = self.headers.get("Cookie") or ""
                for part in cookie.split(";"):
                    name, _, value = part.strip().partition("=")
                    if name == "sessionid":
                        return site.sessions.get(value)
                return None

            def _row(self, identifier, user):
                if not site.scenario.get("tenant_scoped", True):
                    return site.scalar("SELECT * FROM records WHERE id = ?", (identifier,))
                row = site.scalar(
                    "SELECT * FROM records WHERE id = ? AND tenant = ?", (identifier, user["tenant"])
                )
                return row

            def _allowed(self, user, verb, row=None):
                access = site.scenario["access"].get(verb, "none")
                if access == "public":
                    return True
                if not user:
                    return False
                if access == "authenticated":
                    return True
                if access == "staff":
                    return bool(user["staff"])
                if access == "owner":
                    field = site.scenario["ownership"].get("field") or "owner"
                    return row is not None and int(row.get(field) or 0) == int(user["id"])
                return False

            def do_GET(self):  # noqa: N802 - stdlib contract
                parsed = urlparse(self.path)
                path = parsed.path
                if path in site.pages:
                    return self._send(200, site.pages[path].encode("utf-8"), "text/html; charset=utf-8")
                user = self._user()
                base = f"/api/{site.scenario['plural']}/"
                if path == base:
                    if not self._allowed(user, "read"):
                        return self._send(403, {"error": "authentication required"})
                    if not site.scenario.get("tenant_scoped", True):
                        rows = site.query("SELECT * FROM records ORDER BY id")
                    elif user:
                        rows = site.query(
                            "SELECT * FROM records WHERE tenant = ? ORDER BY id", (user["tenant"],)
                        )
                    else:
                        rows = []
                    search = parse_qs(parsed.query).get("q", [""])[0]
                    if search:
                        rows = [
                            row
                            for row in rows
                            if any(search.lower() in str(value).lower() for value in row.values())
                        ]
                    return self._send(200, {"count": len(rows), "results": rows})
                if path.startswith(base):
                    if not self._allowed(user, "read"):
                        return self._send(403, {"error": "authentication required"})
                    identifier = path.rstrip("/").split("/")[-1]
                    row = self._row(identifier, user) if user else (
                        site.scalar("SELECT * FROM records WHERE id = ?", (identifier,))
                        if not site.scenario.get("tenant_scoped", True)
                        else None
                    )
                    if row is None:
                        return self._send(404, {"error": "not found"})
                    return self._send(200, row)
                return self._send(404, {"error": "not found"})

            def do_POST(self):  # noqa: N802 - stdlib contract
                path = urlparse(self.path).path
                scenario = site.scenario
                if path == "/api/login/":
                    payload = self._body()
                    entry = USERS.get(str(payload.get("username") or ""))
                    if not entry or entry[0] != payload.get("password"):
                        return self._send(401, {"error": "invalid credentials"})
                    token = f"session-{payload['username']}-{len(site.sessions) + 1}"
                    user = {
                        "id": {"alice": 1, "bob": 2, "carol": 3}[payload["username"]],
                        "username": payload["username"],
                        "tenant": entry[1],
                        "staff": entry[2],
                    }
                    site.sessions[token] = user
                    return self._send(
                        200, {"user": user}, headers={"Set-Cookie": f"sessionid={token}; Path=/; HttpOnly"}
                    )
                if path == "/api/logout/":
                    cookie = self.headers.get("Cookie") or ""
                    for part in cookie.split(";"):
                        name, _, value = part.strip().partition("=")
                        if name == "sessionid":
                            site.sessions.pop(value, None)
                    return self._send(200, {"signed_out": True})
                user = self._user()
                base = f"/api/{scenario['plural']}/"
                if path == base:
                    if not self._allowed(user, "create"):
                        return self._send(403, {"error": "authentication required"})
                    payload = self._body()
                    values = {}
                    for field in scenario["fields"]:
                        name = field["name"]
                        raw = payload.get(name)
                        if raw is None or str(raw).strip() == "":
                            if field.get("required"):
                                return self._send(
                                    400, {"error": "validation_error", "field": name, "detail": f"{name} is required"}
                                )
                            continue
                        if field["type"] == "int":
                            try:
                                values[name] = int(raw)
                            except (TypeError, ValueError):
                                return self._send(
                                    400, {"error": "validation_error", "field": name, "detail": f"{name} must be a whole number"}
                                )
                        else:
                            values[name] = str(raw)
                    # Server-side identity: a client cannot set owner, tenant,
                    # status or an unknown column (mass assignment).
                    values["owner"] = int(user["id"])
                    values["tenant"] = int(user["tenant"])
                    values["status"] = scenario.get("initial", "")
                    columns = ", ".join(values)
                    marks = ", ".join("?" for _ in values)
                    identifier = site.execute(
                        f"INSERT INTO records ({columns}) VALUES ({marks})", tuple(values.values())
                    )
                    return self._send(
                        201,
                        {
                            "id": identifier,
                            **values,
                            "ignored": sorted(set(payload) - {field["name"] for field in scenario["fields"]}),
                        },
                    )
                if path.startswith(base) and "/transitions/" in path:
                    parts = path.strip("/").split("/")
                    # /api/<plural>/<id>/transitions/<name>/
                    identifier, transition_name = parts[2], parts[4]
                    for transition in scenario.get("transitions") or []:
                        if transition["name"] != transition_name:
                            continue
                        if not user:
                            return self._send(403, {"error": "authentication required"})
                        required = transition.get("actor") or "authenticated"
                        if required == "staff" and not user["staff"]:
                            return self._send(403, {"error": "staff only"})
                        with site._lock:
                            row = self._row(identifier, user)
                            if row is None:
                                return self._send(404, {"error": "not found"})
                            if row.get("status") != transition["from"]:
                                return self._send(409, {"error": "invalid_transition", "status": row.get("status")})
                            site.execute(
                                "UPDATE records SET status = ? WHERE id = ?",
                                (transition["to"], identifier),
                            )
                        return self._send(200, {"id": int(identifier), "status": transition["to"]})
                    return self._send(404, {"error": "not found"})
                return self._send(404, {"error": "not found"})

            def do_PATCH(self):  # noqa: N802 - stdlib contract
                path = urlparse(self.path).path
                user = self._user()
                base = f"/api/{site.scenario['plural']}/"
                if not path.startswith(base) or path == base:
                    return self._send(404, {"error": "not found"})
                if not user:
                    return self._send(403, {"error": "authentication required"})
                identifier = path.rstrip("/").split("/")[-1]
                payload = self._body()
                writable = {field["name"] for field in site.scenario["fields"]}
                with site._lock:
                    row = self._row(identifier, user)
                    if row is None:
                        return self._send(404, {"error": "not found"})
                    if not self._allowed(user, "update", row):
                        return self._send(403, {"error": "not permitted"})
                    updates = {}
                    for name, raw in payload.items():
                        if name in writable:
                            updates[name] = raw
                    for name, raw in updates.items():
                        if str(raw).strip() == "" and name in {
                            field["name"] for field in site.scenario["fields"] if field.get("required")
                        }:
                            return self._send(400, {"error": "validation_error", "field": name})
                    for name, raw in updates.items():
                        site.execute(f"UPDATE records SET {name} = ? WHERE id = ?", (raw, identifier))
                    row = self._row(identifier, user)
                return self._send(200, dict(row))

            def do_DELETE(self):  # noqa: N802 - stdlib contract
                path = urlparse(self.path).path
                user = self._user()
                base = f"/api/{site.scenario['plural']}/"
                if not path.startswith(base) or path == base:
                    return self._send(404, {"error": "not found"})
                if not user:
                    return self._send(403, {"error": "authentication required"})
                identifier = path.rstrip("/").split("/")[-1]
                with site._lock:
                    row = self._row(identifier, user)
                    if row is None:
                        return self._send(404, {"error": "not found"})
                    if not self._allowed(user, "delete", row):
                        return self._send(403, {"error": "not permitted"})
                    site.execute("DELETE FROM records WHERE id = ?", (identifier,))
                return self._send(204, {}, content_type="application/json")

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        return self

    def stop(self):
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None
        if self.thread is not None:
            self.thread.join(timeout=5)
            self.thread = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *exception):
        self.stop()


__all__ = ["FixtureSite", "USERS"]
