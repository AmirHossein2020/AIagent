"""Throwaway experiment: does Playwright's route interception see redirect hops?

The F22 SSRF guard depends on one behavioural fact: if a document redirects to a
destination that policy forbids, can we stop the browser *before* it connects?

This probe starts two local servers (A serves a 302 to B), installs a route
handler that aborts anything addressed to B, navigates to A, and then reports:

* every URL the route handler was called with,
* whether B's HTTP server actually received a request,
* what the navigation produced.

    venv/Scripts/python.exe f22_audit/pw_redirect_probe.py
"""

import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from f19_browser.browser import browser_context  # noqa: E402

HITS = {"a": [], "b": []}
LOOP = threading.local()


def make_server(name, routes):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - stdlib naming
            HITS[name].append(self.path)
            body, headers, status = routes.get(self.path, (b"not found", {}, 404))
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


b_server, b_port = make_server(
    "b",
    {
        "/secret": (b"<html><body><h1>SECRET</h1></body></html>", {}, 200),
        "/img.png": (b"\x89PNG\r\n\x1a\n", {}, 200),
    },
)
a_server, a_port = make_server(
    "a",
    {
        "/": (
            b'<html><body><h1>A</h1><a href="/r">r</a>'
            b'<a href="/sub">sub</a></body></html>',
            {},
            200,
        ),
        "/r": (b"", {"Location": f"http://127.0.0.1:{b_port}/secret"}, 302),
        "/sub": (
            b'<html><body><h1>SUB</h1>'
            b'<img src="http://127.0.0.1:%d/img.png">'
            b"</body></html>" % b_port,
            {},
            200,
        ),
    },
)

seen = []
blocked = []


def handler(route):
    url = route.request.url
    seen.append((url, route.request.resource_type, bool(route.request.redirected_from)))
    if f":{b_port}/" in url:
        blocked.append(url)
        route.abort("blockedbyclient")
        return
    route.continue_()


def main():
    print(f"A port {a_port}  B port {b_port}")
    results = {}
    with browser_context(headless=True) as context:
        context.route("**/*", handler)
        page = context.new_page()
        try:
            response = page.goto(f"http://127.0.0.1:{a_port}/r", wait_until="domcontentloaded", timeout=15_000)
            results["nav_status"] = response.status if response else None
            results["nav_url"] = page.url
            results["body"] = (page.content() or "")[:120]
        except Exception as error:  # noqa: BLE001 - this is the measurement
            results["nav_error"] = f"{type(error).__name__}: {str(error)[:160]}"

        hits_after_redirect = list(HITS["b"])
        results["b_hits_after_redirect"] = hits_after_redirect

        try:
            page.goto(f"http://127.0.0.1:{a_port}/sub", wait_until="domcontentloaded", timeout=15_000)
            page.wait_for_timeout(300)
            results["b_hits_after_subresource"] = list(HITS["b"])
        except Exception as error:  # noqa: BLE001
            results["sub_error"] = f"{type(error).__name__}: {str(error)[:160]}"

    print("\nroute handler saw:")
    for url, kind, was_redirect in seen:
        print(f"  {kind:12} redirected_from={was_redirect!s:5} {url}")
    print("\nblocked by handler:", blocked)
    print("\nA hits:", HITS["a"])
    print("B hits:", HITS["b"])
    print("\nresults:", results)
    a_server.shutdown()
    b_server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
