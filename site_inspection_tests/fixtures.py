"""Two local HTTP servers: a site to inspect, and a trap that must stay untouched.

The trap server exists so that "the private destination was never contacted" can
be asserted as a hit count of zero rather than inferred from a log line.
"""

import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# A 1x1 transparent PNG, used where an image is needed without an asset file.
PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000a49444154789c6360000002000154a24f5f0000000049454e44ae426082"
)

MAIN_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Fixture Documentation Site</title>
  <meta name="description" content="A local fixture used to test generic page inspection.">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="canonical" href="/">
  <link rel="stylesheet" href="/assets/style.css">
  <link rel="icon" href="/assets/favicon.png" sizes="32x32">
  <style>
    body { font-family: "Fixture Sans", Arial, sans-serif; color: #222222; background: #ffffff; }
    h1 { font-size: 32px; font-weight: 700; }
    .card { border-radius: 8px; background: #f4f4f4; }
    .button { border-radius: 4px; background: #3355cc; color: #ffffff; }
  </style>
</head>
<body>
  <header>
    <nav aria-label="Primary">
      <a href="/">Home</a>
      <a href="/about">About</a>
      <a href="/about/">About (slash)</a>
      <a href="/search?q=docs">Search docs</a>
      <a href="/private/secret">Private</a>
      <a href="/binary.pdf">Download</a>
      <a href="https://example.com/external">External</a>
      <a href="#main-content">Skip to content</a>
      <a href="/cycle" rel="nofollow">No follow</a>
    </nav>
  </header>
  <main>
    <section class="hero" id="main-content">
      <h1>Fixture Documentation Site</h1>
      <p>This page exists so inspection can be measured without a third-party site.</p>
      <a class="button" href="/about">Read more</a>
    </section>
    <section class="features">
      <h2>What is tested here</h2>
      <ul class="feature-list">
        <li>Structure extraction</li>
        <li>Form extraction</li>
        <li>Asset references</li>
        <li>Evidence references</li>
      </ul>
    </section>
    <section class="directory">
      <h2>Documents</h2>
      <table>
        <caption>Fixture documents</caption>
        <thead>
          <tr><th>Title</th><th>Kind</th><th>Updated</th></tr>
        </thead>
        <tbody>
          <tr><td>Getting started</td><td>Guide</td><td>2026-01-01</td></tr>
          <tr><td>Reference</td><td>Manual</td><td>2026-02-01</td></tr>
        </tbody>
      </table>
    </section>
    <section class="contact">
      <h2>Contact</h2>
      <form action="/subscribe" method="post">
        <label for="email">Email address</label>
        <input id="email" name="email" type="email" required placeholder="you@example.com">
        <label for="topic">Topic</label>
        <select id="topic" name="topic">
          <option value="docs">Documentation</option>
          <option value="api">API</option>
        </select>
        <label for="message">Message</label>
        <textarea id="message" name="message" rows="4" cols="40"></textarea>
        <input type="checkbox" id="terms" name="terms" required>
        <label for="terms">I accept the terms</label>
        <input type="hidden" name="source" value="fixture">
        <button type="submit">Send message</button>
      </form>
    </section>
    <section class="media">
      <h2>Media</h2>
      <img src="/assets/logo.png" alt="Fixture logo" width="120" height="40">
      <img src="/assets/missing-alt.png">
      <details><summary>More detail</summary><p>Hidden until expanded.</p></details>
      <button type="button" aria-expanded="false" aria-controls="panel">Toggle panel</button>
      <div id="panel" hidden>Panel body</div>
    </section>
  </main>
  <footer>
    <nav aria-label="Footer">
      <a href="/about">About</a>
      <a href="/license">License</a>
    </nav>
    <p>&copy; 2026 Fixture</p>
  </footer>
</body>
</html>
"""

ABOUT_PAGE = """<!doctype html>
<html lang="en">
<head><title>About the fixture</title><link rel="stylesheet" href="/assets/style.css"></head>
<body>
  <header><nav><a href="/">Home</a><a href="/about">About</a></nav></header>
  <main>
    <h1>About</h1>
    <p>Second page, discovered from the first.</p>
    <table><thead><tr><th>Name</th><th>Role</th></tr></thead>
      <tbody><tr><td>Alpha</td><td>Author</td></tr></tbody></table>
    <p><a href="/with-trap-image">A page with an internal image</a></p>
  </main>
</body>
</html>
"""

ABOUT_SLASH_PAGE = """<!doctype html>
<html lang="en"><head><title>About with slash</title></head>
<body><main><h1>About with a trailing slash</h1><p>A distinct route.</p></main></body></html>
"""

QUERY_PAGE = """<!doctype html>
<html lang="en"><head><title>Search results</title></head>
<body><main><h1>Search results</h1><p>Query: {query}</p></main></body></html>
"""

CYCLE_A = """<!doctype html><html lang="en"><head><title>Cycle A</title></head>
<body><main><h1>Cycle A</h1><a href="/cycle2">to B</a></main></body></html>"""

CYCLE_B = """<!doctype html><html lang="en"><head><title>Cycle B</title></head>
<body><main><h1>Cycle B</h1><a href="/cycle">to A</a></main></body></html>"""

JS_SHELL_PAGE = """<!doctype html>
<html lang="en"><head><title>Client rendered</title></head>
<body><div id="root"></div><script>/* nothing renders */</script></body></html>
"""

NO_DESCRIPTION_PAGE = """<!doctype html>
<html><head><title>No metadata</title></head>
<body><main><h1>No metadata</h1><p>No description, no lang attribute.</p></main></body></html>
"""

CSS = """body { color: #222; }
h1 { font-family: "Fixture Sans", Arial, sans-serif; }
.card { border-radius: 8px; }
@media (max-width: 600px) { body { color: #444; } }
"""

NOT_FOUND_PAGE = """<!doctype html><html lang="en"><head><title>Not found</title></head>
<body><h1>404</h1></body></html>"""


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):  # noqa: N802 - stdlib naming
        server = self.server
        path, _, query = self.path.partition("?")
        server.hits.append(self.path)
        route = server.routes.get(path)
        if route is None:
            body, status, headers = NOT_FOUND_PAGE.encode("utf-8"), 404, {"Content-Type": "text/html; charset=utf-8"}
        else:
            body, status, headers = route
            if callable(body):
                body = body(self.path, query)
            if isinstance(body, str):
                body = body.encode("utf-8")
            elif not isinstance(body, bytes):
                # A slow body: produced on demand so a timeout can be exercised.
                body = bytes(body)
            headers = {"Content-Type": "text/html; charset=utf-8", **headers}

        if status == 302:
            self.send_response(302)
            self.send_header("Location", headers["Location"])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        declared = len(body)
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        if "Content-Length" not in headers:
            self.send_header("Content-Length", str(declared))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


class FixtureServer:
    """A controlled site: routes, hit counts, and a configurable robots.txt."""

    def __init__(self):
        self.routes = {}
        self.hits = []
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.routes = self.routes
        self._server.hits = self.hits
        self._server.daemon_threads = True
        self.port = self._server.server_address[1]
        self.origin = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    # ------------------------------------------------------------------ routes
    def page(self, path, body, status=200, headers=None):
        self.routes[path] = (body, status, headers or {})

    def redirect(self, path, location, status=302):
        self.routes[path] = (b"", status, {"Location": location})

    def robots(self, text, status=200):
        self.routes["/robots.txt"] = (text, status, {"Content-Type": "text/plain; charset=utf-8"})

    def hits_for(self, path):
        return sum(1 for hit in self.hits if hit.partition("?")[0] == path)

    # ------------------------------------------------------------------ preset
    def install_default_site(self, trap_url=""):
        # Group order and rule order are both load-bearing here: a naive reader
        # sees "Disallow: /" and blocks the whole site, and a first-match parser
        # sees "Disallow: /private/" first and then treats "Allow: /" as final.
        self.robots(
            "User-agent: FriendlyBot\n"
            "Disallow: /\n"
            "\n"
            "User-agent: *\n"
            "Disallow: /private/\n"
            "Allow: /\n"
            "Crawl-delay: 0\n"
        )
        self.page("/", MAIN_PAGE)
        self.page("/about", ABOUT_PAGE)
        self.page("/about/", ABOUT_SLASH_PAGE)
        self.page("/search", lambda path, query: QUERY_PAGE.format(query=query))
        self.page("/cycle", CYCLE_A)
        self.page("/cycle2", CYCLE_B)
        self.page("/js-shell", JS_SHELL_PAGE)
        self.page("/no-metadata", NO_DESCRIPTION_PAGE)
        self.page("/assets/style.css", CSS, headers={"Content-Type": "text/css"})
        self.page("/assets/logo.png", PNG_BYTES, headers={"Content-Type": "image/png"})
        self.page("/assets/favicon.png", PNG_BYTES, headers={"Content-Type": "image/png"})
        self.page("/binary.pdf", b"%PDF-1.4 fixture", headers={"Content-Type": "application/pdf"})
        self.page("/private/secret", "<html><body><h1>secret</h1></body></html>")
        self.page("/license", "<html lang='en'><head><title>License</title></head><body><h1>License</h1></body></html>")
        self.page("/hop1", b"", status=302, headers={"Location": "/hop2"})
        self.page("/hop2", b"", status=302, headers={"Location": "/final"})
        self.page("/final", "<html lang='en'><head><title>Final hop</title></head><body><h1>Final</h1></body></html>")
        self.page("/loop1", b"", status=302, headers={"Location": "/loop2"})
        self.page("/loop2", b"", status=302, headers={"Location": "/loop1"})
        self.page("/redirect-private", b"", status=302, headers={"Location": f"{trap_url}/secret"})
        self.routes["/slow"] = (_SlowBody(), 200, {"Content-Type": "text/html; charset=utf-8"})
        self.page(
            "/with-trap-image",
            "<html lang='en'><head><title>Trap image</title></head><body><h1>Trap</h1>"
            f"<img src='{trap_url}/pixel.png' alt='trap'></body></html>",
        )
        self.page("/non-html", b"\x00\x01binary", headers={"Content-Type": "application/octet-stream"})
        self.page(
            "/huge",
            "<html lang='en'><body><h1>Huge</h1>" + ("<p>padding</p>" * 4000) + "</body></html>",
        )

    def close(self):
        self._server.shutdown()
        self._server.server_close()


class _SlowBody:
    """A body that is written slowly, to exercise a per-page timeout."""

    def __bytes__(self):
        time.sleep(6)
        return b"<html lang='en'><head><title>Slow</title></head><body><h1>Slow</h1></body></html>"


class TrapServer:
    """A server that must never be reached; every hit is a security failure."""

    def __init__(self):
        self.hits = []
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.routes = {
            "/secret": (b"<html><body><h1>INTERNAL</h1></body></html>", 200, {}),
            "/pixel.png": (PNG_BYTES, 200, {"Content-Type": "image/png"}),
        }
        self._server.hits = self.hits
        self._server.daemon_threads = True
        self.port = self._server.server_address[1]
        self.origin = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self):
        self._server.shutdown()
        self._server.server_close()
