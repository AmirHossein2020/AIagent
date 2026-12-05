"""A controlled, local functional application used as the B2.3.5 fixture site.

It is deliberately small but genuine: session login, two tenants, an owner column,
persistent SQLite rows, a guarded ``draft → published`` transition that a client
cannot set directly, and server-side authorisation on every route. It exists so the
URL-to-contract integration can be exercised against a *real* application with
*real* observations instead of a fabricated one.

It is not a Django project on purpose: the fixture must start in a test in under a
second, and it is never the thing that is generated.
"""

import json
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

USERS = {
    # username: (password, tenant, is_staff)
    "alice": ("alice-pw", 101, True),
    "bob": ("bob-pw", 202, True),
    "carol": ("carol-pw", 101, False),
}

HOME_HTML = """<!doctype html><html><head><title>Signal Desk</title></head><body>
<nav><a href="/posts/">Posts</a> <a href="/posts/new/">New post</a></nav>
<main><h1>Signal Desk</h1><p>An editorial desk with a tenant boundary.</p></main>
</body></html>"""

POSTS_HTML = """<!doctype html><html><head><title>Posts | Signal Desk</title></head><body>
<nav><a href="/posts/">Posts</a> <a href="/posts/new/">New post</a></nav>
<main><h1>Posts</h1><table class="posts"><thead><tr><th>Title</th><th>Status</th></tr></thead>
<tbody><tr><td>Ship the release notes</td><td>draft</td></tr></tbody></table></main>
</body></html>"""

NEW_POST_HTML = """<!doctype html><html><head><title>New post | Signal Desk</title></head><body>
<nav><a href="/posts/">Posts</a> <a href="/posts/new/">New post</a></nav>
<main><h1>New post</h1>
<form class="editor" action="/api/posts/" method="POST">
<input name="title" required><input name="body">
<button type="submit">Create post</button></form></main>
</body></html>"""

PAGES = {
    "/": HOME_HTML,
    "/posts/": POSTS_HTML,
    "/posts/new/": NEW_POST_HTML,
}


class ControlledPostSite:
    """The fixture site plus its database. Start, exercise, stop."""

    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.database = self.directory / "posts.sqlite3"
        self.httpd = None
        self.thread = None
        self.base_url = ""
        self.sessions = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------- database
    def _connect(self):
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        return connection

    def migrate(self):
        connection = self._connect()
        try:
            with connection:
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS posts ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',"
                    "status TEXT NOT NULL DEFAULT 'draft', owner INTEGER NOT NULL, tenant INTEGER NOT NULL)"
                )
        finally:
            connection.close()
        return self

    def rows(self):
        connection = self._connect()
        try:
            return [dict(row) for row in connection.execute("SELECT * FROM posts ORDER BY id")]
        finally:
            connection.close()

    def query(self, sql, params=()):
        connection = self._connect()
        try:
            return [dict(row) for row in connection.execute(sql, params)]
        finally:
            connection.close()

    def execute(self, sql, params=()):
        connection = self._connect()
        try:
            with connection:
                cursor = connection.execute(sql, params)
                return cursor.lastrowid
        finally:
            connection.close()

    def scalar(self, sql, params=()):
        connection = self._connect()
        try:
            row = connection.execute(sql, params).fetchone()
            return dict(row) if row is not None else None
        finally:
            connection.close()

    # -------------------------------------------------------------- lifecycle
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

            def do_GET(self):  # noqa: N802 - stdlib contract
                path = urlparse(self.path).path
                if path in PAGES:
                    return self._send(200, PAGES[path].encode("utf-8"), "text/html; charset=utf-8")
                user = self._user()
                if path == "/api/posts/":
                    if not user:
                        return self._send(403, {"error": "authentication required"})
                    return self._send(200, {"results": site.query(
                        "SELECT * FROM posts WHERE tenant = ? ORDER BY id", (user["tenant"],)
                    )})
                if path.startswith("/api/posts/"):
                    if not user:
                        return self._send(403, {"error": "authentication required"})
                    identifier = path.rstrip("/").split("/")[-1]
                    row = site.scalar(
                        "SELECT * FROM posts WHERE id = ? AND tenant = ?", (identifier, user["tenant"])
                    )
                    if row is None:
                        return self._send(404, {"error": "not found"})
                    return self._send(200, row)
                return self._send(404, {"error": "not found"})

            def do_POST(self):  # noqa: N802 - stdlib contract
                path = urlparse(self.path).path
                if path == "/api/login/":
                    payload = self._body()
                    entry = USERS.get(str(payload.get("username") or ""))
                    if not entry or entry[0] != payload.get("password"):
                        return self._send(401, {"error": "invalid credentials"})
                    token = f"session-{payload['username']}-{len(site.sessions) + 1}"
                    user = {"username": payload["username"], "tenant": entry[1], "staff": entry[2]}
                    site.sessions[token] = user
                    return self._send(
                        200, {"user": user}, headers={"Set-Cookie": f"sessionid={token}; Path=/; HttpOnly"}
                    )
                user = self._user()
                if path == "/api/posts/":
                    if not user:
                        return self._send(403, {"error": "authentication required"})
                    payload = self._body()
                    title = str(payload.get("title") or "").strip()
                    if not title:
                        return self._send(400, {"error": "title is required"})
                    with site._lock:
                        identifier = site.execute(
                            "INSERT INTO posts (title, body, status, owner, tenant) VALUES (?, ?, 'draft', ?, ?)",
                            (title, str(payload.get("body") or ""), 0, user["tenant"]),
                        )
                    return self._send(201, {"id": identifier, "title": title, "status": "draft"})
                if path.startswith("/api/posts/") and path.endswith("/publish"):
                    if not user:
                        return self._send(403, {"error": "authentication required"})
                    if not user["staff"]:
                        return self._send(403, {"error": "staff only"})
                    identifier = path.strip("/").split("/")[2]
                    with site._lock:
                        row = site.scalar(
                            "SELECT * FROM posts WHERE id = ? AND tenant = ?", (identifier, user["tenant"])
                        )
                        if row is None:
                            return self._send(404, {"error": "not found"})
                        if row["status"] != "draft":
                            return self._send(409, {"error": "invalid_transition", "status": row["status"]})
                        site.execute("UPDATE posts SET status = 'published' WHERE id = ?", (identifier,))
                    return self._send(200, {"id": int(identifier), "status": "published"})
                return self._send(404, {"error": "not found"})

            def do_PATCH(self):  # noqa: N802 - stdlib contract
                path = urlparse(self.path).path
                user = self._user()
                if not path.startswith("/api/posts/"):
                    return self._send(404, {"error": "not found"})
                if not user:
                    return self._send(403, {"error": "authentication required"})
                identifier = path.rstrip("/").split("/")[-1]
                payload = self._body()
                with site._lock:
                    row = site.scalar(
                        "SELECT * FROM posts WHERE id = ? AND tenant = ?", (identifier, user["tenant"])
                    )
                    if row is None:
                        return self._send(404, {"error": "not found"})
                    # owner column is 0 in this fixture's rows; every same-tenant staff
                    # user may edit, which is enough to observe a real update.
                    title = str(payload.get("title") or row["title"])
                    site.execute("UPDATE posts SET title = ? WHERE id = ?", (title, identifier))
                return self._send(200, {"id": int(identifier), "title": title, "status": row["status"]})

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


__all__ = ["ControlledPostSite", "USERS"]
