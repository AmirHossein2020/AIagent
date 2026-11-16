"""Fetch documents ourselves, from an address the guard has already approved.

Why this exists, measured rather than assumed: with ``context.route("**/*")``
installed, Playwright intercepts subresources but **not** the redirect hops of a
document navigation. A page returning ``302 Location: http://127.0.0.1:<port>/``
had the browser follow the hop and the internal server *received the request*
while the route handler was never called. Request interception therefore cannot
be the only defence.

So documents are fetched here:

* the guard resolves and approves the URL,
* the connection is opened to that resolved address, with the host name used for
  TLS SNI and the ``Host`` header -- so there is no second resolution for an
  attacker to win, which is what makes rebinding ineffective for page loads,
* redirects are followed by this loop, and each hop is approved **before** any
  connection is attempted,
* the bytes are handed back for the browser to render, so the browser never
  performs a document request at all.

Subresources are still the browser's job; they are proxied through the same
decision in :mod:`site_inspection.guard`.
"""

import gzip
import http.client
import socket
import ssl
import time
import zlib
from dataclasses import dataclass, field

from site_inspection.urls import UrlRejected, canonicalize, split_url

REDIRECT_STATUSES = (301, 302, 303, 307, 308)
HTML_TYPES = ("text/html", "application/xhtml+xml")

# Headers that must not be copied onto a fulfilled response: the body we hand the
# browser is already decoded, and connection framing is Playwright's business.
DROP_HEADERS = frozenset(
    {"content-encoding", "content-length", "transfer-encoding", "connection", "keep-alive"}
)


class FetchFailed(RuntimeError):
    """A document could not be retrieved. ``reason`` is machine-readable."""

    def __init__(self, reason, detail="", url=""):
        self.reason = reason
        self.detail = detail
        self.url = url
        super().__init__(f"{reason}: {detail or url}")

    def to_dict(self):
        return {"url": self.url, "reason": self.reason, "detail": self.detail}


@dataclass
class FetchedResponse:
    requested_url: str
    final_url: str
    status: int
    headers: dict
    body: bytes
    redirects: list = field(default_factory=list)
    elapsed_seconds: float = 0.0
    address: str = ""

    @property
    def content_type(self):
        return (self.headers.get("content-type") or "").split(";")[0].strip().lower()

    @property
    def is_html(self):
        return self.content_type in HTML_TYPES

    def fulfill_headers(self):
        """Headers safe to replay when the browser renders these bytes."""
        return {key: value for key, value in self.headers.items() if key not in DROP_HEADERS}


class DocumentFetcher:
    """Bounded, guarded, address-pinned GETs for documents and robots.txt."""

    def __init__(self, guard, limits, log=None):
        self.guard = guard
        self.limits = limits
        self.log = log or (lambda message: None)

    # ------------------------------------------------------------------ public
    def fetch(self, url, max_bytes=None):
        """GET ``url``, following validated redirects.

        Raises :class:`UrlRejected` when a hop is refused by policy and
        :class:`FetchFailed` for transport problems. A refused redirect means the
        destination was never contacted.
        """
        max_bytes = max_bytes or self.limits.max_document_bytes
        started = time.monotonic()
        current = canonicalize(url, max_length=self.limits.max_url_length)
        chain = []

        for _hop in range(self.limits.max_redirects + 1):
            verdict = self.guard.require(current, kind="document")
            parts = split_url(verdict.url, max_length=self.limits.max_url_length)
            address = verdict.addresses[0]
            status, headers, body = self._request_once(parts, address, max_bytes)

            location = headers.get("location")
            if status in REDIRECT_STATUSES and location:
                try:
                    target = canonicalize(
                        location, base=verdict.url, max_length=self.limits.max_url_length
                    )
                except UrlRejected as rejected:
                    raise UrlRejected(
                        rejected.url, "redirect_target", f"redirect Location is unusable: {rejected}"
                    ) from rejected
                chain.append({"from": verdict.url, "to": target, "status": status})
                # Validate before connecting. A private target here ends the fetch
                # and the internal address is never contacted.
                next_verdict = self.guard.check(target, kind="document")
                if not next_verdict.allowed:
                    raise UrlRejected(
                        target,
                        next_verdict.reason,
                        f"redirect from {verdict.url} refused: {next_verdict.detail}",
                    )
                self.log(f"redirect {status} {verdict.url} -> {target}")
                current = target
                continue

            return FetchedResponse(
                requested_url=canonicalize(url, max_length=self.limits.max_url_length),
                final_url=verdict.url,
                status=status,
                headers=headers,
                body=body,
                redirects=chain,
                elapsed_seconds=round(time.monotonic() - started, 3),
                address=address,
            )

        raise FetchFailed(
            "redirect_loop",
            f"{self.limits.max_redirects} redirects exceeded at {current}",
            url=current,
        )

    # ---------------------------------------------------------------- internal
    def _request_once(self, parts, address, max_bytes):
        timeout = max(1.0, self.limits.navigation_timeout_ms / 1000.0)
        sock = None
        try:
            sock = socket.create_connection((address, parts.port), timeout=timeout)
            if parts.scheme == "https":
                context = ssl.create_default_context()
                # SNI and certificate checks use the host name, never the IP.
                sock = context.wrap_socket(sock, server_hostname=parts.host)
            connection = http.client.HTTPConnection(parts.host, parts.port, timeout=timeout)
            connection.sock = sock
            connection.putrequest("GET", parts.request_target, skip_host=True, skip_accept_encoding=True)
            connection.putheader("Host", parts.host_header)
            connection.putheader("User-Agent", self.limits.user_agent)
            connection.putheader("Accept", "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5")
            # Identity keeps the body usable without a decoder, which matters
            # because we replay these bytes to the browser unchanged.
            connection.putheader("Accept-Encoding", "identity")
            connection.putheader("Connection", "close")
            connection.endheaders()
            response = connection.getresponse()

            declared = response.getheader("Content-Length")
            if declared and declared.isdigit() and int(declared) > max_bytes:
                raise FetchFailed(
                    "too_large",
                    f"Content-Length {declared} exceeds {max_bytes} bytes",
                    url=parts.canonical,
                )
            body = response.read(max_bytes + 1)
            if len(body) > max_bytes:
                raise FetchFailed(
                    "too_large", f"body exceeds {max_bytes} bytes", url=parts.canonical
                )
            headers = {}
            for key, value in response.getheaders():
                headers[key.lower()] = value
            body = self._decode(body, headers, parts.canonical)
            return response.status, headers, body
        except FetchFailed:
            raise
        except ssl.SSLError as error:
            raise FetchFailed("tls", f"{type(error).__name__}: {error}", url=parts.canonical) from error
        except socket.timeout as error:
            raise FetchFailed("timeout", f"{timeout}s exceeded: {error}", url=parts.canonical) from error
        except (OSError, http.client.HTTPException) as error:
            raise FetchFailed(
                "connection", f"{type(error).__name__}: {error}", url=parts.canonical
            ) from error
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass

    @staticmethod
    def _decode(body, headers, url):
        encoding = (headers.get("content-encoding") or "identity").lower().strip()
        if encoding in ("", "identity"):
            return body
        try:
            if encoding in ("gzip", "x-gzip"):
                return gzip.decompress(body)
            if encoding == "deflate":
                try:
                    return zlib.decompress(body)
                except zlib.error:
                    return zlib.decompress(body, -zlib.MAX_WBITS)
        except (OSError, zlib.error) as error:
            raise FetchFailed(
                "encoding", f"could not decode {encoding} body: {error}", url=url
            ) from error
        raise FetchFailed(
            "encoding", f"unsupported content-encoding '{encoding}' (asked for identity)", url=url
        )
