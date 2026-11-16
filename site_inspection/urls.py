"""URL normalisation and the address policy that blocks internal networks.

Two separate jobs live here, and keeping them apart matters:

* ``canonicalize`` decides what a URL *is*: scheme, host, port, path, query, with
  the fragment removed. Crawl identity depends on it, so it is deterministic and
  independent of any network state.
* ``UrlGuard`` decides whether that URL may be *contacted*: resolve the host, look
  at every address it answers with, and refuse anything that is not a public
  internet address.

The guard is consulted for the entry URL, for every crawl destination, for every
redirect hop and for every subresource. It is not sufficient on its own -- a
browser resolves names again when it connects, which is why documents are fetched
by :mod:`site_inspection.transport` from an already-validated IP, and why the
browser request layer re-asks the guard for each request (see
:mod:`site_inspection.guard`).
"""

import ipaddress
import posixpath
import socket
from dataclasses import dataclass
from typing import Optional
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

ALLOWED_SCHEMES = ("http", "https")
DEFAULT_PORTS = {"http": 80, "https": 443}

# Addresses that are never acceptable targets, with the reason reported to the
# caller. ``is_global`` already covers most of them; the explicit checks make the
# intent readable and keep behaviour stable across Python versions.
BLOCKED_V4_NETWORKS = (
    "0.0.0.0/8",        # "this host on this network"
    "10.0.0.0/8",       # private
    "100.64.0.0/10",    # CGNAT (carrier-grade NAT, not public)
    "127.0.0.0/8",      # loopback
    "169.254.0.0/16",   # link-local, includes cloud metadata endpoints
    "172.16.0.0/12",    # private
    "192.0.0.0/24",     # IETF protocol assignments
    "192.168.0.0/16",   # private
    "198.18.0.0/15",    # benchmarking
    "224.0.0.0/4",      # multicast
    "240.0.0.0/4",      # reserved + broadcast
)
BLOCKED_V6_NETWORKS = (
    "::/128",           # unspecified
    "::1/128",          # loopback
    "fc00::/7",         # unique local
    "fe80::/10",        # link-local
    "ff00::/8",         # multicast
    "2001:db8::/32",    # documentation
)
_BLOCKED_V4 = tuple(ipaddress.ip_network(net) for net in BLOCKED_V4_NETWORKS)
_BLOCKED_V6 = tuple(ipaddress.ip_network(net) for net in BLOCKED_V6_NETWORKS)

# The two metadata services that matter most in hosted environments.
METADATA_ADDRESSES = ("169.254.169.254", "fd00:ec2::254")


class UrlRejected(ValueError):
    """A URL that must not be fetched, with a machine-readable reason."""

    def __init__(self, url, reason, detail=""):
        self.url = url
        self.reason = reason
        self.detail = detail
        message = f"{reason}: {detail or url}"
        super().__init__(message)

    def to_dict(self):
        return {"url": self.url, "reason": self.reason, "detail": self.detail}


class DnsError(RuntimeError):
    """Name resolution failed (no addresses, timeout, malformed name)."""


@dataclass(frozen=True)
class AddressPolicy:
    """Which network destinations are acceptable.

    ``allow_loopback``/``allow_private`` exist for local fixtures in the test
    suite. The CLI never sets them; a test asserts that they default to False and
    that the fixture server is unreachable without them.
    """

    allow_loopback: bool = False
    allow_private: bool = False
    # Ports beyond the scheme default that may be contacted (e.g. 8080).
    allowed_ports: tuple = ()
    # Ports that are never contacted, even when the switches above are permissive.
    # Used to keep an inspection away from admin ports, and by the test suite to
    # prove a redirect destination was refused before any connection.
    denied_ports: tuple = ()
    max_host_length: int = 253


@dataclass(frozen=True)
class UrlParts:
    scheme: str
    host: str          # lowercase, IDNA-encoded, no brackets
    port: int
    path: str
    query: str

    @property
    def is_default_port(self):
        return self.port == DEFAULT_PORTS[self.scheme]

    @property
    def origin(self):
        host = f"[{self.host}]" if ":" in self.host else self.host
        if self.is_default_port:
            return f"{self.scheme}://{host}"
        return f"{self.scheme}://{host}:{self.port}"

    @property
    def host_header(self):
        host = f"[{self.host}]" if ":" in self.host else self.host
        if self.is_default_port:
            return host
        return f"{host}:{self.port}"

    @property
    def canonical(self):
        host = f"[{self.host}]" if ":" in self.host else self.host
        netloc = host if self.is_default_port else f"{host}:{self.port}"
        return urlunsplit((self.scheme, netloc, self.path, self.query, ""))

    @property
    def request_target(self):
        """What goes on the HTTP request line."""
        return f"{self.path}?{self.query}" if self.query else self.path


def _normalise_path(path):
    """Resolve dot segments, keep a trailing slash, ensure a leading slash."""
    trailing = path.endswith("/")
    normalised = posixpath.normpath(path)
    if normalised in (".", ""):
        normalised = "/"
    if not normalised.startswith("/"):
        normalised = "/" + normalised
    if trailing and not normalised.endswith("/"):
        normalised += "/"
    # A double leading slash is a different path on some servers; normpath keeps
    # it, and that is correct, but the scheme separator is not part of it.
    while normalised.startswith("//"):
        normalised = normalised[1:]
    return quote(normalised, safe="/%:@!$&'()*+,;=-._~")


def split_url(url, max_length=2048):
    """Parse and canonicalise into :class:`UrlParts`. Raises :class:`UrlRejected`."""
    if not isinstance(url, str) or not url.strip():
        raise UrlRejected(str(url), "malformed", "empty URL")
    candidate = url.strip()
    if len(candidate) > max_length:
        raise UrlRejected(candidate, "length", f"{len(candidate)} characters exceeds {max_length}")
    if any(char in candidate for char in ("\n", "\r", "\x00", " ", "\t")):
        raise UrlRejected(candidate, "malformed", "whitespace or control characters in URL")

    parts = urlsplit(candidate)
    scheme = (parts.scheme or "").lower()
    if scheme not in ALLOWED_SCHEMES:
        raise UrlRejected(candidate, "scheme", f"unsupported scheme '{scheme or '<none>'}'")
    if parts.username is not None or parts.password is not None:
        raise UrlRejected(candidate, "credentials", "URL embeds credentials")
    if not parts.netloc:
        raise UrlRejected(candidate, "host", "URL has no host")

    host = parts.hostname or ""
    if not host:
        raise UrlRejected(candidate, "host", "URL has no host")
    if len(host) > 253:
        raise UrlRejected(candidate, "host", "host longer than 253 characters")
    if host.endswith("."):
        host = host[:-1]
    try:
        # IDNA keeps a unicode host from silently becoming a different ASCII name
        # at connection time.
        host = host.encode("idna").decode("ascii").lower() if not _is_ip_literal(host) else host.lower()
    except UnicodeError as error:
        raise UrlRejected(candidate, "host", f"host is not a valid DNS name: {error}") from error
    if not host or ".." in host or host.startswith("-") or host.startswith("."):
        raise UrlRejected(candidate, "host", "malformed host")

    try:
        port = parts.port
    except ValueError as error:
        raise UrlRejected(candidate, "port", f"invalid port: {error}") from error
    if port is None:
        port = DEFAULT_PORTS[scheme]
    if not 1 <= port <= 65535:
        raise UrlRejected(candidate, "port", f"port {port} out of range")

    return UrlParts(
        scheme=scheme,
        host=host,
        port=port,
        path=_normalise_path(parts.path or "/"),
        query=parts.query or "",
    )


def _is_ip_literal(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def canonicalize(url, base=None, max_length=2048):
    """The canonical string form used for crawl identity.

    The fragment is dropped, so ``/page#top`` and ``/page#bottom`` are one page.
    A trailing slash is *kept*: ``/about`` and ``/about/`` are different request
    targets and servers are free to answer them differently, so merging them
    would be a correctness bug rather than a normalisation.
    """
    if base:
        url = urljoin(base, url)
    return split_url(url, max_length=max_length).canonical


def origin_of(url, max_length=2048):
    return split_url(url, max_length=max_length).origin


def is_address_allowed(address, policy):
    """``(allowed, reason)`` for a single resolved address."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False, "not_an_ip"
    if str(ip) in METADATA_ADDRESSES:
        return False, "metadata"
    # Specific categories first: 0.0.0.0/8 and 224.0.0.0/4 are also inside the
    # broad "blocked" ranges below, and "reserved"/"multicast" is the more useful
    # reason to report.
    if ip.is_unspecified:
        return False, "reserved"
    if ip.is_multicast:
        return False, "multicast"
    # ::1 is inside IPv6's reserved ::/8, so loopback must be classified first.
    if ip.is_loopback:
        return (True, "loopback_allowed") if policy.allow_loopback else (False, "loopback")
    if ip.is_reserved:
        return False, "reserved"
    if ip.is_link_local:
        return (True, "link_local_allowed") if policy.allow_private else (False, "link_local")
    private = (
        any(ip in network for network in _BLOCKED_V4)
        if ip.version == 4
        else any(ip in network for network in _BLOCKED_V6)
    )
    if private:
        return (True, "private_allowed") if policy.allow_private else (False, "private")
    if not ip.is_global:
        return (True, "non_global_allowed") if policy.allow_private else (False, "non_global")
    return True, "public"


class Resolver:
    """Name resolution with an optional tiny cache and no silent guessing."""

    def __init__(self, ttl_seconds=0.0):
        self.ttl_seconds = ttl_seconds
        self._cache = {}

    def resolve(self, host, port=None, now=None):
        key = (host, port)
        if self.ttl_seconds > 0 and key in self._cache:
            addresses, stamp = self._cache[key]
            clock = now if now is not None else _monotonic()
            if clock - stamp <= self.ttl_seconds:
                return addresses
        try:
            infos = socket.getaddrinfo(host, port or 0, proto=socket.IPPROTO_TCP)
        except (socket.gaierror, UnicodeError, OSError) as error:
            raise DnsError(f"could not resolve {host}: {error}") from error
        addresses = tuple(dict.fromkeys(info[4][0] for info in infos))
        if not addresses:
            raise DnsError(f"{host} resolved to no addresses")
        if self.ttl_seconds > 0:
            self._cache[key] = (addresses, now if now is not None else _monotonic())
        return addresses


def _monotonic():
    import time

    return time.monotonic()


@dataclass(frozen=True)
class Verdict:
    allowed: bool
    url: str
    host: str
    origin: str
    addresses: tuple
    reason: str
    detail: str = ""

    def to_dict(self):
        return {
            "allowed": self.allowed,
            "url": self.url,
            "host": self.host,
            "reason": self.reason,
            "detail": self.detail,
        }


class UrlGuard:
    """Decide whether a URL may be contacted, and remember rebinding attempts.

    Every host keeps the address set it first answered with. A later resolution
    that shares no address with that first set is treated as a rebinding attempt
    and the host is blocked for the rest of the inspection. Legitimate round-robin
    DNS that returns a stable subset keeps working; a name that suddenly resolves
    somewhere else does not.

    Residual risk, stated plainly: between this check and the browser's own
    connect there is still a window. Documents are fetched from the validated IP
    by :mod:`site_inspection.transport`, which closes that window for page loads;
    subresources are proxied through the same validated decision but are connected
    by the browser, so a same-instant rebind cannot be ruled out for them.
    """

    def __init__(self, policy=None, resolver=None, max_url_length=2048):
        self.policy = policy or AddressPolicy()
        self.resolver = resolver or Resolver()
        self.max_url_length = max_url_length
        self.first_seen = {}
        self.rebinds = []
        self.denials = []

    # ------------------------------------------------------------------ core
    def check(self, url, kind="document", base=None):
        """Classify one URL. Never raises; inspect ``Verdict.allowed``."""
        try:
            canonical = canonicalize(url, base=base, max_length=self.max_url_length)
        except UrlRejected as rejected:
            return self._deny(rejected.url, "", "", rejected.reason, rejected.detail)

        try:
            parts = split_url(canonical, max_length=self.max_url_length)
        except UrlRejected as rejected:  # pragma: no cover - canonicalize just passed
            return self._deny(canonical, "", "", rejected.reason, rejected.detail)

        if not self._port_allowed(parts):
            return self._deny(
                canonical,
                parts.host,
                parts.origin,
                "port",
                f"port {parts.port} is not allowed; allowed: "
                f"{sorted(set(DEFAULT_PORTS.values()) | set(self.policy.allowed_ports))}",
            )

        try:
            addresses = self.resolver.resolve(parts.host, parts.port)
        except DnsError as error:
            return self._deny(canonical, parts.host, parts.origin, "dns", str(error))

        reason = ""
        for address in addresses:
            allowed, why = is_address_allowed(address, self.policy)
            if not allowed:
                reason = why
                break
        if reason:
            return self._deny(
                canonical,
                parts.host,
                parts.origin,
                "address",
                f"{parts.host} resolves to a {reason} address ({', '.join(addresses)})",
            )

        rebind = self._rebind_detail(parts.host, addresses)
        if rebind:
            return self._deny(canonical, parts.host, parts.origin, "dns_rebind", rebind)

        return Verdict(
            allowed=True,
            url=canonical,
            host=parts.host,
            origin=parts.origin,
            addresses=addresses,
            reason="allowed",
        )

    def require(self, url, kind="document", base=None):
        verdict = self.check(url, kind=kind, base=base)
        if not verdict.allowed:
            raise UrlRejected(verdict.url or str(url), verdict.reason, verdict.detail)
        return verdict

    # --------------------------------------------------------------- helpers
    def _port_allowed(self, parts):
        if parts.port in self.policy.denied_ports:
            return False
        if parts.port == DEFAULT_PORTS[parts.scheme]:
            return True
        if parts.port in self.policy.allowed_ports:
            return True
        # Local fixtures run on ephemeral ports; the policy already had to opt in
        # to private addresses, so the port restriction follows the same switch.
        if self.policy.allow_loopback or self.policy.allow_private:
            return True
        return False

    def _rebind_detail(self, host, addresses):
        seen = self.first_seen.get(host)
        if seen is None:
            self.first_seen[host] = frozenset(addresses)
            return ""
        if self.first_seen[host] & frozenset(addresses):
            # Overlap means normal multi-address DNS; widen the remembered set.
            self.first_seen[host] = self.first_seen[host] | frozenset(addresses)
            return ""
        detail = (
            f"{host} answered with {sorted(self.first_seen[host])} earlier and "
            f"{sorted(addresses)} now"
        )
        self.rebinds.append({"host": host, "first": sorted(self.first_seen[host]), "now": sorted(addresses)})
        return detail

    def _deny(self, url, host, origin, reason, detail):
        verdict = Verdict(
            allowed=False, url=url, host=host, origin=origin, addresses=(), reason=reason, detail=detail
        )
        self.denials.append(verdict.to_dict())
        return verdict


def same_origin(url, other):
    try:
        return origin_of(url) == origin_of(other)
    except UrlRejected:
        return False


def registrable_host(host):
    """A very small eTLD+1 helper: enough to decide "same site" redirects.

    Not a public-suffix implementation, and deliberately so: importing a suffix
    list is a dependency this phase does not need. Two labels are treated as one
    site (``python.org``), which is what entry-redirect decisions need.
    """
    labels = [label for label in host.split(".") if label]
    if len(labels) <= 2:
        return host
    # Keep a two-label public suffix such as co.uk together.
    if labels[-2] in {"co", "com", "org", "net", "ac", "gov", "edu"} and len(labels[-1]) <= 3:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def is_binary_destination(url):
    """True for links that are files, not pages, and must not enter the crawl."""
    try:
        path = urlsplit(url).path.lower()
    except ValueError:
        return False
    if not path:
        return False
    suffix = posixpath.splitext(path)[1]
    return suffix in BINARY_SUFFIXES


BINARY_SUFFIXES = frozenset(
    """
    .png .jpg .jpeg .gif .webp .avif .bmp .ico .svg .tif .tiff
    .pdf .zip .gz .tgz .bz2 .xz .rar .7z .tar
    .css .js .mjs .map .json .xml .txt .csv .ics .woff .woff2 .ttf .eot .otf
    .mp3 .mp4 .webm .wav .ogg .avi .mov .mkv .flac
    .doc .docx .xls .xlsx .ppt .pptx .odt .ods
    .exe .msi .dmg .pkg .deb .rpm .apk .ipa .jar .war
    """.split()
)
