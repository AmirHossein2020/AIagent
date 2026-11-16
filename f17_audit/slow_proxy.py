"""A deliberately slow reverse proxy used to audit the generated UI's loading state.

It forwards /api/* to the Django server and adds a fixed delay before answering,
so the browser can be observed while requests are still in flight. Audit-only:
it is never imported by the generator.
"""

import os
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TARGET = os.environ.get("F17_TARGET", "http://127.0.0.1:8030")
DELAY = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8031


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _proxy(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        time.sleep(DELAY)
        request = urllib.request.Request(
            TARGET + self.path,
            data=body,
            method=self.command,
            headers={key: value for key, value in self.headers.items() if key.lower() != "host"},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = response.read()
                status = response.status
                headers = response.headers
        except urllib.error.HTTPError as error:
            payload = error.read()
            status = error.code
            headers = error.headers
        self.send_response(status)
        self.send_header("Content-Length", str(len(payload)))
        content_type = headers.get("Content-Type") if headers else None
        if content_type:
            self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(payload)

    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = _proxy

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    print(f"slow proxy on :{PORT} -> {TARGET} (+{DELAY}s)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
