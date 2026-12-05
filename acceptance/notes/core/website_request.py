"""Recognise a reference website in the user's request.

A domain on its own is a complete instruction: inspect that website and build a new
site inspired by it. The generic planner must never see ``dukadoll.com`` because it
would read the domain as a project name and invent CRUD resources from it.

Only two shapes route here:

* the whole request is a URL or a bare domain (``dukadoll.com``);
* the request starts with a URL or bare domain, followed by a comma, semicolon or
  line break and additional instructions.

A domain mentioned inside ordinary prose (``build a shop like dukadoll.com``) is not
URL-only input and stays with the existing pipeline.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit

# A DNS name with at least one dot and a letters-only TLD. Deliberately excludes
# sentence punctuation and paths so "example.com." at the end of a sentence is not
# mistaken for the whole request.
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_DOMAIN = rf"(?:{_LABEL}\.)+[a-z]{{2,63}}"
_HOST = rf"(?:www\.)?{_DOMAIN}"
_ORIGIN = rf"(?:https?://)?{_HOST}(?::\d{{1,5}})?"

URL_ONLY = re.compile(rf"^\s*(?P<url>{_ORIGIN})(?P<path>/[^\s]*)?\s*$", re.IGNORECASE)
URL_WITH_INSTRUCTIONS = re.compile(
    rf"^\s*(?P<url>{_ORIGIN})(?P<path>/[^\s,;]*)?\s*[,;\n]\s*(?P<instructions>.+?)\s*$",
    re.IGNORECASE | re.DOTALL,
)

@dataclass(frozen=True)
class WebsiteRequest:
    """A normalized reference URL plus any extra instructions the user wrote."""

    url: str
    instructions: str
    raw: str

    @property
    def domain(self) -> str:
        return urlsplit(self.url).netloc.lower()

    @property
    def is_url_only(self) -> bool:
        return not self.instructions


def normalize_url(text: str) -> str:
    """Return a canonical ``https://`` URL for a URL or bare domain."""
    raw = text.strip()
    if not re.match(r"^[a-z][a-z0-9+.-]*://", raw, re.IGNORECASE):
        raw = "https://" + raw
    parts = urlsplit(raw)
    host = (parts.hostname or "").lower()
    if not host:
        raise ValueError(f"not a website address: {text!r}")
    port = f":{parts.port}" if parts.port and parts.port not in (80, 443) else ""
    path = parts.path or "/"
    return urlunsplit(("https", host + port, path, parts.query, ""))


def parse_website_request(text: str) -> WebsiteRequest | None:
    """A reference request, or ``None`` when the prompt is ordinary prose."""
    prompt = (text or "").strip()
    if not prompt:
        return None
    match = URL_ONLY.fullmatch(prompt)
    instructions = ""
    if not match:
        match = URL_WITH_INSTRUCTIONS.match(prompt)
        if not match:
            return None
        instructions = match.group("instructions").strip()
        if not instructions:
            return None
    candidate = (match.group("url") + (match.group("path") or "")).strip()
    host = (urlsplit(candidate if "://" in candidate else "https://" + candidate).hostname or "").lower()
    if not host:
        return None
    try:
        url = normalize_url(candidate)
    except ValueError:
        return None
    return WebsiteRequest(url=url, instructions=instructions, raw=prompt)
