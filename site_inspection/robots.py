"""robots.txt, fetched through the guard and evaluated with RFC 9309 semantics.

Two defects were measured before this module was written, and both are now tests:

**Group blindness.** The earlier probe in this repository read every ``Disallow:``
line regardless of its ``User-agent:`` group and concluded python.org's root was
forbidden. The root is disallowed for ``HTTrack``/``puf``/``MSIECrawler``, not for
``*``. Rules are therefore grouped by agent, and only groups that name us (or
``*``) apply.

**First-match-wins.** ``urllib.robotparser`` returns the *first* rule that matches
a path. RFC 9309 requires the *longest* match to win, with ties resolved in favour
of ``Allow``. A site with ``Disallow: /`` plus ``Allow: /docs/`` would be crawled
wrongly by the stdlib parser -- exactly the shape of robots.txt most large sites
publish. The stdlib is kept in the test suite as a cross-check for the cases where
the two agree, not as the implementation.

Status handling:

* ``2xx``          -- parse and obey.
* ``401``/``403``  -- access is not granted; the whole origin is disallowed.
* ``404``/``410``  -- no robots.txt; crawling is unrestricted.
* ``429``/``5xx``  -- temporarily unavailable; assume complete disallow.
* network failure  -- unrestricted, recorded as a warning: a local transport
  problem is not the site's policy, and blocking everything would make the tool
  silently useless.
"""

import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from site_inspection.transport import FetchFailed
from site_inspection.urls import UrlRejected

MAX_ROBOTS_BYTES = 512 * 1024


def bot_token(user_agent):
    """The token a robots.txt group would name, e.g. ``AIDeveloper-SiteInspection``."""
    return (user_agent or "").split("/")[0].strip().split()[0] or "AIDeveloper-SiteInspection"


@dataclass(frozen=True)
class Rule:
    allow: bool
    pattern: str

    @property
    def specificity(self):
        return len(self.pattern.replace("*", "").replace("$", ""))


@dataclass
class Group:
    agents: list = field(default_factory=list)
    rules: list = field(default_factory=list)
    crawl_delay: float = 0.0
    sitemaps: list = field(default_factory=list)


def parse_rules(lines):
    """Parse robots.txt into agent groups (a group may name several agents)."""
    groups = []
    current = None
    seen_rules = False
    sitemaps = []

    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        name, _, value = line.partition(":")
        name = name.strip().lower()
        value = value.strip()

        if name == "sitemap":
            if value:
                sitemaps.append(value)
            continue
        if name == "user-agent":
            if current is None or seen_rules:
                current = Group()
                groups.append(current)
                seen_rules = False
            if value:
                current.agents.append(value.lower())
            continue
        if current is None:
            # A rule before any user-agent line belongs to no group.
            continue
        if name in ("allow", "disallow"):
            seen_rules = True
            if value:
                current.rules.append(Rule(allow=name == "allow", pattern=value))
        elif name == "crawl-delay":
            seen_rules = True
            try:
                current.crawl_delay = float(value)
            except ValueError:
                pass

    for group in groups:
        group.sitemaps = list(sitemaps)
    return groups, sitemaps


def _agent_matches(agent, token, user_agent):
    if agent == "*":
        return True
    needle = agent.split("/")[0].strip()
    return bool(needle) and (token.lower().startswith(needle) or user_agent.lower().startswith(needle))


def _pattern_matches(pattern, target):
    """RFC 9309 matching: ``*`` is any run of characters, a trailing ``$`` anchors."""
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    regex = ".*".join(re.escape(part) for part in body.split("*"))
    regex = "^" + regex + ("$" if anchored else "")
    try:
        return re.match(regex, target) is not None
    except re.error:  # pragma: no cover - re.escape makes this unreachable
        return False


@dataclass
class RobotsPolicy:
    origin: str
    url: str = ""
    status: int = 0
    allow_all: bool = True
    disallow_all: bool = False
    crawl_delay: float = 0.0
    sitemaps: list = field(default_factory=list)
    rules: list = field(default_factory=list)
    token: str = ""
    matched_groups: int = 0
    error: str = ""
    _groups: list = field(default_factory=list)

    def __post_init__(self):
        if self._groups and not self.allow_all and not self.disallow_all:
            delays = [group.crawl_delay for group in self._groups if group.crawl_delay]
            self.crawl_delay = max(delays) if delays else 0.0

    def allows(self, url):
        if self.disallow_all:
            return False
        if self.allow_all or not self._groups:
            return True
        target = self._target(url)
        best = None
        for group in self._groups:
            for rule in group.rules:
                if not _pattern_matches(rule.pattern, target):
                    continue
                if best is None or rule.specificity > best.specificity:
                    best = rule
                elif rule.specificity == best.specificity and rule.allow:
                    # A tie goes to Allow.
                    best = rule
        return True if best is None else best.allow

    def reason_for(self, url):
        return "" if self.allows(url) else "robots"

    @staticmethod
    def _target(url):
        parts = urlsplit(url)
        path = parts.path or "/"
        return f"{path}?{parts.query}" if parts.query else path

    def to_dict(self):
        return {
            "origin": self.origin,
            "url": self.url,
            "status": self.status,
            "allow_all": self.allow_all,
            "disallow_all": self.disallow_all,
            "crawl_delay": self.crawl_delay,
            "sitemaps": self.sitemaps[:10],
            "rules": self.rules,
            "matched_groups": self.matched_groups,
            "user_agent_token": self.token,
            "error": self.error,
        }


class RobotsCache:
    """One policy per origin, fetched at most once per inspection."""

    def __init__(self, fetcher, limits, log=None):
        self.fetcher = fetcher
        self.limits = limits
        self.log = log or (lambda message: None)
        self.token = bot_token(limits.user_agent)
        self.user_agent = limits.user_agent
        self._cache = {}

    def policy_for(self, origin):
        if origin in self._cache:
            return self._cache[origin]
        policy = self._fetch(origin)
        self._cache[origin] = policy
        return policy

    def build(self, origin, text, status=200):
        """Parse robots text without fetching (used by tests and callers)."""
        policy = RobotsPolicy(origin=origin, url=f"{origin}/robots.txt", status=status, token=self.token)
        decided = self._apply_status(policy, status)
        return decided if decided is not None else self._apply_text(policy, text)

    def _apply_status(self, policy, status):
        """RFC 9309 status policy. Returns the finished policy, or None to parse."""
        policy.status = status
        if status in (401, 403):
            policy.allow_all = False
            policy.disallow_all = True
            policy.error = f"HTTP {status}: access to robots.txt is not granted"
            return policy
        if 400 <= status < 500:
            policy.allow_all = True
            policy.error = "" if status in (404, 410) else f"HTTP {status}: treated as absent"
            return policy
        if status == 429 or status >= 500:
            policy.allow_all = False
            policy.disallow_all = True
            policy.error = f"HTTP {status}: robots.txt temporarily unavailable"
            return policy
        if status >= 300:
            policy.allow_all = True
            policy.error = f"unexpected status {status}"
            return policy
        return None

    def _apply_text(self, policy, text):
        lines = text.splitlines()
        groups, sitemaps = parse_rules(lines)
        policy.sitemaps = sitemaps[:10]
        policy.rules = [
            line.strip() for line in lines if line.strip() and not line.strip().startswith("#")
        ][:25]
        matching = [group for group in groups if any(_agent_matches(a, self.token, self.user_agent) for a in group.agents)]
        specific = [group for group in matching if "*" not in group.agents]
        chosen = specific or matching
        policy.matched_groups = len(chosen)
        policy._groups = chosen
        policy.allow_all = not chosen
        policy.__post_init__()
        return policy

    def _fetch(self, origin):
        url = f"{origin.rstrip('/')}/robots.txt"
        policy = RobotsPolicy(origin=origin, url=url, token=self.token)
        try:
            response = self.fetcher.fetch(url, max_bytes=MAX_ROBOTS_BYTES)
        except UrlRejected as rejected:
            policy.error = f"{rejected.reason}: {rejected.detail}"
            self.log(f"robots.txt not fetched ({rejected.reason}) for {origin}")
            return policy
        except FetchFailed as failed:
            policy.error = f"{failed.reason}: {failed.detail}"
            self.log(f"robots.txt unavailable ({failed.reason}) for {origin}; crawling unrestricted")
            return policy

        policy.url = response.final_url or url
        decided = self._apply_status(policy, response.status)
        if decided is not None:
            return decided
        return self._apply_text(policy, response.body.decode("utf-8", errors="replace"))


def origin_of(url):
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"
