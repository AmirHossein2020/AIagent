"""Tests for site inspection: URL security, crawl bounds, extraction, evidence.

The security tests are the important ones. Each one names the failure it prevents:

* a document that redirects to an internal address must be refused **before** the
  connection is attempted (measured: Playwright's route interception does not see
  document redirect hops, so intercepting is not enough);
* a subresource pointing at an internal address must be blocked, and the internal
  server must record zero hits;
* every discovered crawl destination must pass the same address policy, so a
  public page cannot smuggle the crawler onto a private host through a link.

Deleting a security test here to make a build pass would remove the only evidence
that the guard does anything.
"""

import unittest
from unittest.mock import patch

from site_inspection.frontier import Frontier
from site_inspection.limits import InspectionLimits
from site_inspection.model import (
    BASIS_INFERRED,
    BASIS_OBSERVED,
    fact,
    evidence,
    walk_facts,
)
from site_inspection.robots import RobotsCache, parse_rules
from site_inspection.runner import inspect_site
from site_inspection.transport import DocumentFetcher, FetchFailed
from site_inspection.urls import (
    AddressPolicy,
    DnsError,
    Resolver,
    UrlGuard,
    UrlRejected,
    canonicalize,
    is_address_allowed,
)
from site_inspection_tests.fixtures import FixtureServer, TrapServer

LOCAL = AddressPolicy(allow_loopback=True)


class StubResolver(Resolver):
    """Deterministic DNS answers; each answer is consumed once, then reused."""

    def __init__(self, answers):
        super().__init__()
        self.answers = {host: list(values) for host, values in answers.items()}
        self.calls = []

    def resolve(self, host, port=None, now=None):
        self.calls.append((host, port))
        queue = self.answers.get(host)
        if not queue:
            raise DnsError(f"no stub answer for {host}")
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        return tuple(answer) if isinstance(answer, (list, tuple)) else (answer,)


def limits_for(origin, trap_port=None, **overrides):
    """Limits that allow exactly one local fixture and refuse one trap port."""
    policy = AddressPolicy(allow_loopback=True, denied_ports=(trap_port,) if trap_port else ())
    settings = {"politeness_delay_seconds": 0.0}
    settings.update(overrides)
    return InspectionLimits(address_policy=policy, **settings)


class TestCanonicalize(unittest.TestCase):
    def test_http_and_https_keep_scheme(self):
        self.assertEqual(canonicalize("http://example.com"), "http://example.com/")
        self.assertEqual(canonicalize("https://example.com/a"), "https://example.com/a")

    def test_default_port_is_dropped(self):
        self.assertEqual(canonicalize("https://example.com:443/a"), "https://example.com/a")
        self.assertEqual(canonicalize("http://example.com:80/a"), "http://example.com/a")

    def test_non_default_port_is_kept(self):
        self.assertEqual(canonicalize("http://example.com:8080/a"), "http://example.com:8080/a")

    def test_fragment_is_removed(self):
        self.assertEqual(canonicalize("https://example.com/a#top"), "https://example.com/a")
        self.assertEqual(canonicalize("https://example.com/a#top"), canonicalize("https://example.com/a#bottom"))

    def test_trailing_slash_is_preserved(self):
        self.assertNotEqual(canonicalize("https://example.com/about"), canonicalize("https://example.com/about/"))

    def test_query_is_preserved(self):
        self.assertNotEqual(canonicalize("https://example.com/s?q=a"), canonicalize("https://example.com/s?q=b"))

    def test_empty_path_becomes_root(self):
        self.assertEqual(canonicalize("https://example.com"), "https://example.com/")

    def test_dot_segments_are_resolved(self):
        self.assertEqual(canonicalize("https://example.com/a/../b"), "https://example.com/b")
        self.assertEqual(canonicalize("https://example.com/a/./b"), "https://example.com/a/b")

    def test_host_is_lowercased(self):
        self.assertEqual(canonicalize("https://Example.COM/Path"), "https://example.com/Path")

    def test_relative_url_resolves_against_base(self):
        self.assertEqual(canonicalize("../x", base="https://example.com/a/b/c"), "https://example.com/a/x")

    def test_credentials_rejected(self):
        with self.assertRaises(UrlRejected) as caught:
            canonicalize("https://user:pass@example.com/")
        self.assertEqual(caught.exception.reason, "credentials")

    def test_unsupported_schemes_rejected(self):
        for url in (
            "ftp://example.com/",
            "file:///etc/passwd",
            "javascript:alert(1)",
            "data:text/html,<h1>x</h1>",
            "mailto:someone@example.com",
            "ws://example.com/socket",
        ):
            with self.subTest(url=url):
                with self.assertRaises(UrlRejected) as caught:
                    canonicalize(url)
                self.assertIn(caught.exception.reason, ("scheme", "host", "malformed"))

    def test_control_characters_rejected(self):
        with self.assertRaises(UrlRejected):
            canonicalize("https://example.com/a b")

    def test_overlong_url_rejected(self):
        with self.assertRaises(UrlRejected) as caught:
            canonicalize("https://example.com/" + "a" * 3000)
        self.assertEqual(caught.exception.reason, "length")


class TestAddressPolicy(unittest.TestCase):
    def test_public_addresses_allowed(self):
        for address in ("8.8.8.8", "1.1.1.1", "2606:4700:4700::1111"):
            with self.subTest(address=address):
                allowed, _ = is_address_allowed(address, AddressPolicy())
                self.assertTrue(allowed)

    def test_internal_addresses_refused(self):
        cases = {
            "127.0.0.1": "loopback",
            "10.0.0.5": "private",
            "192.168.1.10": "private",
            "172.16.4.4": "private",
            "100.64.0.1": "private",
            "169.254.169.254": "metadata",
            "0.0.0.0": "reserved",
            "224.0.0.1": "multicast",
            "::1": "loopback",
            "fd00::1": "private",
            "fe80::1": "link_local",
            "::": "reserved",
        }
        for address, reason in cases.items():
            with self.subTest(address=address):
                allowed, why = is_address_allowed(address, AddressPolicy())
                self.assertFalse(allowed)
                self.assertEqual(why, reason)

    def test_loopback_is_not_allowed_by_default(self):
        self.assertFalse(AddressPolicy().allow_loopback)
        allowed, _ = is_address_allowed("127.0.0.1", AddressPolicy())
        self.assertFalse(allowed)

    def test_metadata_refused_even_when_private_addresses_are_allowed(self):
        policy = AddressPolicy(allow_private=True, allow_loopback=True)
        allowed, why = is_address_allowed("169.254.169.254", policy)
        self.assertFalse(allowed)
        self.assertEqual(why, "metadata")


class TestUrlGuard(unittest.TestCase):
    def test_private_ip_literal_is_denied(self):
        verdict = UrlGuard(AddressPolicy()).check("http://10.1.2.3/admin")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "address")

    def test_guard_denial_is_recorded(self):
        guard = UrlGuard(AddressPolicy())
        guard.check("http://127.0.0.1/")
        self.assertEqual(len(guard.denials), 1)
        self.assertEqual(guard.denials[0]["reason"], "address")

    def test_host_resolving_to_private_address_is_denied(self):
        resolver = StubResolver({"internal.example": ["10.0.0.7"]})
        verdict = UrlGuard(AddressPolicy(), resolver=resolver).check("http://internal.example/")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "address")
        self.assertIn("10.0.0.7", verdict.detail)

    def test_dns_failure_is_denied_not_ignored(self):
        verdict = UrlGuard(AddressPolicy(), resolver=StubResolver({})).check("http://nope.example/")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "dns")

    def test_rebinding_is_detected(self):
        # A public-to-public flip: the address policy alone would allow both, so
        # this isolates the rebinding detector.
        resolver = StubResolver({"flip.example": [["93.184.216.34"], ["93.184.216.99"]]})
        guard = UrlGuard(AddressPolicy(), resolver=resolver)
        first = guard.check("http://flip.example/")
        self.assertTrue(first.allowed)
        second = guard.check("http://flip.example/other")
        self.assertFalse(second.allowed)
        self.assertEqual(second.reason, "dns_rebind")
        self.assertEqual(len(guard.rebinds), 1)

    def test_flip_to_private_address_is_blocked_as_an_address(self):
        resolver = StubResolver({"flip.example": [["93.184.216.34"], ["10.0.0.9"]]})
        guard = UrlGuard(AddressPolicy(), resolver=resolver)
        self.assertTrue(guard.check("http://flip.example/").allowed)
        second = guard.check("http://flip.example/other")
        self.assertFalse(second.allowed)
        self.assertEqual(second.reason, "address")

    def test_stable_multi_address_dns_is_not_a_rebind(self):
        resolver = StubResolver({"multi.example": [["93.184.216.34", "93.184.216.35"], ["93.184.216.35"]]})
        guard = UrlGuard(AddressPolicy(), resolver=resolver)
        self.assertTrue(guard.check("http://multi.example/").allowed)
        self.assertTrue(guard.check("http://multi.example/b").allowed)
        self.assertEqual(guard.rebinds, [])

    def test_denied_port_is_refused(self):
        guard = UrlGuard(AddressPolicy(allow_loopback=True, denied_ports=(9000,)))
        verdict = guard.check("http://127.0.0.1:9000/secret")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "port")

    def test_require_raises_with_reason(self):
        with self.assertRaises(UrlRejected) as caught:
            UrlGuard(AddressPolicy()).require("http://127.0.0.1/")
        self.assertEqual(caught.exception.reason, "address")


class TestTransport(unittest.TestCase):
    def setUp(self):
        self.site = FixtureServer()
        self.trap = TrapServer()
        self.site.install_default_site(trap_url=self.trap.origin)
        self.addCleanup(self.site.close)
        self.addCleanup(self.trap.close)

    def test_same_origin_redirect_chain_is_followed(self):
        guard = UrlGuard(LOCAL)
        fetcher = DocumentFetcher(guard, limits_for(self.site.origin))
        response = fetcher.fetch(f"{self.site.origin}/hop1")
        self.assertEqual(response.status, 200)
        self.assertTrue(response.final_url.endswith("/final"))
        self.assertEqual([hop["status"] for hop in response.redirects], [302, 302])
        self.assertIn("Final", response.body.decode("utf-8"))

    def test_redirect_to_private_port_is_refused_before_connecting(self):
        guard = UrlGuard(AddressPolicy(allow_loopback=True, denied_ports=(self.trap.port,)))
        fetcher = DocumentFetcher(guard, limits_for(self.site.origin, trap_port=self.trap.port))
        attempts = []
        real = __import__("socket").create_connection

        def spy(address, *args, **kwargs):
            attempts.append(address)
            return real(address, *args, **kwargs)

        with patch("site_inspection.transport.socket.create_connection", side_effect=spy):
            with self.assertRaises(UrlRejected) as caught:
                fetcher.fetch(f"{self.site.origin}/redirect-private")

        self.assertEqual(caught.exception.reason, "port")
        self.assertEqual([address[1] for address in attempts], [self.site.port])
        self.assertEqual(self.trap.hits, [])

    def test_redirect_loop_is_bounded(self):
        guard = UrlGuard(LOCAL)
        fetcher = DocumentFetcher(guard, limits_for(self.site.origin, max_redirects=3))
        with self.assertRaises(FetchFailed) as caught:
            fetcher.fetch(f"{self.site.origin}/loop1")
        self.assertEqual(caught.exception.reason, "redirect_loop")

    def test_body_size_limit_is_enforced(self):
        guard = UrlGuard(LOCAL)
        fetcher = DocumentFetcher(guard, limits_for(self.site.origin, max_document_bytes=1024))
        with self.assertRaises(FetchFailed) as caught:
            fetcher.fetch(f"{self.site.origin}/huge")
        self.assertEqual(caught.exception.reason, "too_large")

    def test_non_html_content_type_is_reported(self):
        guard = UrlGuard(LOCAL)
        fetcher = DocumentFetcher(guard, limits_for(self.site.origin))
        response = fetcher.fetch(f"{self.site.origin}/non-html")
        self.assertFalse(response.is_html)
        self.assertEqual(response.content_type, "application/octet-stream")

    def test_missing_page_returns_404_without_raising(self):
        guard = UrlGuard(LOCAL)
        fetcher = DocumentFetcher(guard, limits_for(self.site.origin))
        response = fetcher.fetch(f"{self.site.origin}/definitely-missing")
        self.assertEqual(response.status, 404)


class TestRobots(unittest.TestCase):
    def setUp(self):
        self.limits = InspectionLimits()
        self.cache = RobotsCache(fetcher=None, limits=self.limits)

    def policy(self, text, status=200):
        return self.cache.build("https://example.com", text, status=status)

    def test_other_agent_group_does_not_block_us(self):
        text = (
            "User-agent: HTTrack\nDisallow: /\n\n"
            "User-agent: *\nAllow: /\nDisallow: /webstats/\n"
        )
        policy = self.policy(text)
        self.assertTrue(policy.allows("https://example.com/"))
        self.assertFalse(policy.allows("https://example.com/webstats/x"))

    def test_longest_match_wins_over_first_match(self):
        text = "User-agent: *\nDisallow: /\nAllow: /docs/\n"
        policy = self.policy(text)
        self.assertFalse(policy.allows("https://example.com/private"))
        self.assertTrue(policy.allows("https://example.com/docs/guide"))

    def test_tie_goes_to_allow(self):
        text = "User-agent: *\nDisallow: /page\nAllow: /page\n"
        self.assertTrue(self.policy(text).allows("https://example.com/page"))

    def test_wildcard_and_end_anchor(self):
        text = "User-agent: *\nDisallow: /*.pdf$\nDisallow: /tmp*\n"
        policy = self.policy(text)
        self.assertFalse(policy.allows("https://example.com/files/a.pdf"))
        self.assertTrue(policy.allows("https://example.com/files/a.pdf?x=1"))
        self.assertFalse(policy.allows("https://example.com/tmpfile"))
        self.assertTrue(policy.allows("https://example.com/page"))

    def test_crawl_delay_is_read(self):
        policy = self.policy("User-agent: *\nCrawl-delay: 2.5\nDisallow: /x\n")
        self.assertAlmostEqual(policy.crawl_delay, 2.5)

    def test_specific_group_wins_over_star(self):
        text = (
            "User-agent: *\nDisallow: /\n\n"
            "User-agent: AIDeveloper-SiteInspection\nAllow: /\nDisallow: /private/\n"
        )
        policy = self.policy(text)
        self.assertTrue(policy.allows("https://example.com/about"))
        self.assertFalse(policy.allows("https://example.com/private/x"))

    def test_forbidden_robots_blocks_everything(self):
        policy = self.policy("", status=403)
        self.assertTrue(policy.disallow_all)
        self.assertFalse(policy.allows("https://example.com/"))

    def test_missing_robots_allows_everything(self):
        policy = self.policy("", status=404)
        self.assertTrue(policy.allow_all)
        self.assertTrue(policy.allows("https://example.com/"))

    def test_server_error_blocks_everything(self):
        policy = self.policy("", status=503)
        self.assertTrue(policy.disallow_all)

    def test_parse_rules_groups_multiple_agents(self):
        groups, sitemaps = parse_rules(
            ["User-agent: a", "User-agent: b", "Disallow: /x", "", "Sitemap: https://e/s.xml", "User-agent: *", "Disallow: /y"]
        )
        self.assertEqual(groups[0].agents, ["a", "b"])
        self.assertEqual(len(groups[0].rules), 1)
        self.assertEqual(sitemaps, ["https://e/s.xml"])

    def test_python_org_style_file_allows_root(self):
        """The exact defect the probe hit: a hostile group must not close the site."""
        text = (
            "User-agent: HTTrack\nDisallow: /\n"
            "User-agent: puf\nDisallow: /\n"
            "User-agent: MSIECrawler\nDisallow: /\n"
            "User-agent: Krugle\nAllow: /\nDisallow: /~guido/orlijn/\nDisallow: /webstats/\n"
            "User-agent: *\nDisallow: /~guido/orlijn/\nDisallow: /webstats/\n"
        )
        policy = self.policy(text)
        self.assertTrue(policy.allows("https://www.python.org/"))
        self.assertTrue(policy.allows("https://www.python.org/docs/"))
        self.assertFalse(policy.allows("https://www.python.org/webstats/"))


class TestFrontier(unittest.TestCase):
    def setUp(self):
        self.limits = InspectionLimits(max_pages=5, max_depth=2, politeness_delay_seconds=0.0)
        self.frontier = Frontier("https://example.com", self.limits)

    def test_same_origin_accepted(self):
        self.assertIsNone(self.frontier.push("https://example.com/a", 0))
        self.assertEqual(self.frontier.pending, 1)

    def test_cross_origin_refused(self):
        skip = self.frontier.push("https://other.example/a", 0)
        self.assertIsNotNone(skip)
        self.assertEqual(skip.reason, "cross_origin")

    def test_fragment_deduplicated(self):
        self.frontier.push("https://example.com/page", 0)
        self.frontier.push("https://example.com/page#one", 0)
        self.frontier.push("https://example.com/page#two", 0)
        self.assertEqual(self.frontier.pending, 1)
        self.assertEqual(self.frontier.duplicates, 2)

    def test_query_strings_are_distinct(self):
        self.frontier.push("https://example.com/s?q=a", 0)
        self.frontier.push("https://example.com/s?q=b", 0)
        self.assertEqual(self.frontier.pending, 2)

    def test_trailing_slash_is_distinct(self):
        self.frontier.push("https://example.com/about", 0)
        self.frontier.push("https://example.com/about/", 0)
        self.assertEqual(self.frontier.pending, 2)

    def test_binary_destination_refused(self):
        skip = self.frontier.push("https://example.com/report.pdf", 0)
        self.assertEqual(skip.reason, "binary")

    def test_unsupported_scheme_refused(self):
        skip = self.frontier.push("mailto:someone@example.com", 0)
        self.assertIn(skip.reason, ("scheme", "host", "malformed"))

    def test_depth_limit(self):
        self.assertIsNone(self.frontier.push("https://example.com/deep", 2))
        skip = self.frontier.push("https://example.com/deeper", 3)
        self.assertEqual(skip.reason, "depth")

    def test_page_budget(self):
        for index in range(5):
            self.assertIsNone(self.frontier.push(f"https://example.com/p{index}", 0))
        skip = self.frontier.push("https://example.com/overflow", 0)
        self.assertEqual(skip.reason, "page_limit")
        self.assertIn("pages", self.frontier.limits_hit)

    def test_nofollow_refusal_is_recorded(self):
        record = self.frontier.refuse("https://example.com/x", "nofollow", "rel=nofollow", depth=1)
        self.assertEqual(record.reason, "nofollow")
        self.assertEqual(self.frontier.pending, 0)


class TestEvidenceModel(unittest.TestCase):
    def test_observed_fact_requires_evidence(self):
        with self.assertRaises(ValueError):
            fact("value", BASIS_OBSERVED, [])

    def test_inferred_fact_requires_confidence(self):
        with self.assertRaises(ValueError):
            fact("value", BASIS_INFERRED, evidence=[evidence("page", "https://e/")])

    def test_confidence_is_bounded(self):
        with self.assertRaises(ValueError):
            fact("value", BASIS_INFERRED, confidence=1.4, evidence=[evidence("page", "https://e/")])

    def test_unknown_evidence_kind_rejected(self):
        with self.assertRaises(ValueError):
            evidence("vibes", "x")

    def test_walk_facts_finds_nested(self):
        payload = {"a": {"b": [fact(1, evidence=[evidence("page", "https://e/")])]}}
        found = list(walk_facts(payload))
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][0], "a.b[0]")


class InspectionFixture(unittest.TestCase):
    """Shared live fixture: one inspected site, one trap that must stay silent."""

    @classmethod
    def setUpClass(cls):
        cls.site = FixtureServer()
        cls.trap = TrapServer()
        cls.site.install_default_site(trap_url=cls.trap.origin)

    @classmethod
    def tearDownClass(cls):
        cls.site.close()
        cls.trap.close()

    def limits(self, **overrides):
        defaults = dict(
            max_pages=8,
            max_depth=1,
            politeness_delay_seconds=0.0,
            capture_screenshots=False,
            measure_mobile=False,
        )
        defaults.update(overrides)
        return limits_for(self.site.origin, trap_port=None, **defaults)


class TestExtractionLive(InspectionFixture):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.result = inspect_site(
            cls.site.origin + "/",
            limits=limits_for(
                cls.site.origin,
                trap_port=cls.trap.port,
                max_pages=1,
                max_depth=0,
                politeness_delay_seconds=0.0,
                capture_screenshots=False,
                measure_mobile=False,
            ),
        )
        cls.page = cls.result.pages[0] if cls.result.pages else None

    def test_page_was_inspected(self):
        self.assertIsNotNone(self.page)
        self.assertTrue(self.page.ok, self.page.error)
        self.assertEqual(self.page.status, 200)

    def test_identity_facts(self):
        identity = self.page.identity
        self.assertEqual(identity["title"]["value"], "Fixture Documentation Site")
        self.assertEqual(identity["lang"]["value"], "en")
        self.assertEqual(identity["status"]["value"], 200)
        self.assertEqual(identity["status"]["basis"], BASIS_OBSERVED)
        self.assertTrue(identity["status"]["evidence"])

    def test_landmarks_and_headings(self):
        landmarks = self.page.structure["landmarks"]["value"]
        self.assertEqual(landmarks["header"], 1)
        self.assertEqual(landmarks["nav"], 2)
        self.assertEqual(landmarks["main"], 1)
        self.assertEqual(landmarks["footer"], 1)
        outline = self.page.structure["heading_outline"]
        self.assertEqual(outline["h1_count"], 1)
        self.assertEqual(outline["levels"][:3], [1, 2, 2])
        self.assertIn("Fixture Documentation Site", [item["text"] for item in outline["items"]])

    def test_sections_carry_inferred_roles_with_confidence(self):
        sections = self.page.structure["sections"]
        self.assertGreaterEqual(len(sections), 5)
        roles = [section["role"] for section in sections]
        self.assertTrue(all(role["basis"] == BASIS_INFERRED for role in roles))
        self.assertTrue(all(role["confidence"] <= 1 for role in roles))
        self.assertTrue(all(role["evidence"] for role in roles))

    def test_form_controls_labels_and_required(self):
        self.assertEqual(len(self.page.forms), 1)
        form = self.page.forms[0]
        self.assertEqual(form["method"], "POST")
        self.assertTrue(form["action"].endswith("/subscribe"))
        self.assertEqual(form["required_count"], 2)
        labels = [control["label"] for control in form["controls"]]
        self.assertIn("Email address", labels)
        select = next(control for control in form["controls"] if control["tag"] == "select")
        self.assertEqual([option["label"] for option in select["options"]], ["Documentation", "API"])
        textarea = next(control for control in form["controls"] if control["tag"] == "textarea")
        self.assertEqual(textarea["rows"], "4")
        self.assertEqual(form["submit_label"], "Send message")

    def test_table_and_lists(self):
        table = self.page.tables[0]
        self.assertEqual(table["columns"], ["Title", "Kind", "Updated"])
        self.assertEqual(table["row_count"], 3)  # header + two data rows
        self.assertEqual(table["sample_row"], ["Getting started", "Guide", "2026-01-01"])
        self.assertTrue(any(item["item_count"] == 4 for item in self.page.lists))

    def test_assets_and_images(self):
        images = self.page.assets["images"]
        self.assertGreaterEqual(len(images), 2)
        logo = next(image for image in images if image["src"].endswith("logo.png"))
        self.assertEqual(logo["alt"], "Fixture logo")
        self.assertGreaterEqual(proto_width(logo), 1)
        self.assertIn("/assets/style.css", " ".join(self.page.assets["stylesheets"]))
        self.assertEqual(self.page.assets["images_without_alt"], 1)
        self.assertFalse(self.page.assets["mirrored"])

    def test_styles_palette_and_fonts(self):
        self.assertTrue(self.page.styles["palette"])
        self.assertTrue(self.page.styles["typography"])
        self.assertEqual(self.page.styles["palette_fact"]["basis"], BASIS_OBSERVED)
        families = [item["value"] for item in self.page.styles["typography"]]
        self.assertTrue(any("Fixture Sans" in family for family in families))

    def test_interactions_are_candidates_not_actions(self):
        candidates = self.page.interactions["candidates"]
        self.assertTrue(candidates)
        self.assertTrue(all(item["effect"]["basis"] == BASIS_INFERRED for item in candidates))
        kinds = {item["kind"] for item in candidates}
        self.assertIn("aria-expanded", kinds)
        self.assertIn("summary", kinds)

    def test_no_evidence_problems(self):
        self.assertEqual(self.result.evidence_problems(), [])

    def test_coverage_ratio_is_complete(self):
        coverage = self.result.coverage()
        self.assertGreater(coverage["observed"], 10)
        self.assertEqual(coverage["evidence_ratio"], 1.0)

    def test_every_selector_evidence_resolves_in_the_dom(self):
        """An evidence ref that does not select anything is a fabricated citation."""
        from f19_browser.browser import browser_context
        from site_inspection.limits import InspectionLimits as Limits

        refs = set()
        for _, item in self.page.facts():
            for ref in item.get("evidence", []):
                if ref.get("kind") == "selector" and ref.get("ref"):
                    refs.add(ref["ref"])
        for section in self.page.structure.get("sections", []):
            if section.get("css"):
                refs.add(section["css"])
        for form in self.page.forms:
            if form.get("css"):
                refs.add(form["css"])
        self.assertTrue(refs)

        guard = UrlGuard(AddressPolicy(allow_loopback=True))
        fetcher = DocumentFetcher(guard, Limits(address_policy=guard.policy))
        landing = fetcher.fetch(self.site.origin + "/")
        with browser_context(headless=True) as context:
            page = context.new_page()
            page.route("**/*", lambda route: route.fulfill(
                status=landing.status,
                headers=landing.fulfill_headers(),
                body=landing.body,
            ))
            page.goto(landing.final_url, wait_until="domcontentloaded")
            missing = [
                ref for ref in refs
                if page.evaluate("(sel) => document.querySelectorAll(sel).length", ref) == 0
            ]
        self.assertEqual(missing, [], f"evidence refs that select nothing: {missing}")


def proto_width(image):
    return image["natural"][0] if image.get("natural") else 0


class TestRunnerLive(InspectionFixture):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.result = inspect_site(
            cls.site.origin + "/",
            limits=limits_for(
                cls.site.origin,
                trap_port=cls.trap.port,
                max_pages=8,
                max_depth=2,
                politeness_delay_seconds=0.0,
                capture_screenshots=False,
                measure_mobile=False,
            ),
        )
        cls.urls = {page.url: page for page in cls.result.pages}

    def test_multiple_pages_discovered(self):
        self.assertGreaterEqual(len(self.result.inspected_pages), 3)

    def test_landing_document_requested_once(self):
        self.assertEqual(self.site.hits_for("/"), 1, "the landing document was fetched twice")

    def test_fragment_never_became_a_page(self):
        self.assertFalse([url for url in self.urls if "#" in url])

    def test_trailing_slash_variant_is_distinct(self):
        self.assertTrue(any(url.endswith("/about") for url in self.urls))
        self.assertTrue(any(url.endswith("/about/") for url in self.urls))

    def test_robots_disallowed_path_skipped(self):
        reasons = {skip.url: skip.reason for skip in self.result.skipped}
        self.assertEqual(reasons.get(f"{self.site.origin}/private/secret"), "robots")

    def test_binary_and_cross_origin_skipped(self):
        reasons = {skip.url: skip.reason for skip in self.result.skipped}
        self.assertEqual(reasons.get(f"{self.site.origin}/binary.pdf"), "binary")
        self.assertEqual(reasons.get("https://example.com/external"), "cross_origin")

    def test_nofollow_recorded(self):
        reasons = {skip.url: skip.reason for skip in self.result.skipped}
        self.assertEqual(reasons.get(f"{self.site.origin}/cycle"), "nofollow")

    def test_cycle_terminates(self):
        self.assertLessEqual(len(self.result.pages), 8)
        self.assertGreaterEqual(len(self.result.pages), 1)

    def test_skipped_reasons_are_machine_readable(self):
        for skip in self.result.skipped:
            self.assertTrue(skip.reason)
            self.assertNotIn(" ", skip.reason)

    def test_no_evidence_problems_across_pages(self):
        self.assertEqual(self.result.evidence_problems(), [])

    def test_trap_server_never_contacted(self):
        self.assertEqual(self.trap.hits, [], "a subresource reached the internal trap server")
        blocked = {(item.url, item.reason) for item in self.result.blocked_requests}
        self.assertIn((f"{self.trap.origin}/pixel.png", "port"), blocked)


class TestRunnerSecurityLive(InspectionFixture):
    def test_redirect_to_internal_address_is_refused_end_to_end(self):
        result = inspect_site(
            f"{self.site.origin}/redirect-private",
            limits=limits_for(
                self.site.origin,
                trap_port=self.trap.port,
                max_pages=1,
                politeness_delay_seconds=0.0,
                capture_screenshots=False,
                measure_mobile=False,
            ),
        )
        self.assertEqual(result.pages, [])
        self.assertEqual({error["stage"] for error in result.errors}, {"landing"})
        self.assertEqual(result.errors[0]["reason"], "port")
        self.assertEqual(self.trap.hits, [])

    def test_loopback_fixture_refused_without_opt_in(self):
        result = inspect_site(
            f"{self.site.origin}/",
            limits=InspectionLimits(max_pages=1, politeness_delay_seconds=0.0),
        )
        self.assertEqual(result.pages, [])
        self.assertEqual(result.errors[0]["stage"], "url")
        # The ephemeral port is refused before resolution even runs; either
        # refusal is the point -- the fixture is unreachable without the opt-in.
        self.assertIn(result.errors[0]["reason"], ("address", "port"))

    def test_private_ip_entry_is_refused(self):
        result = inspect_site("http://169.254.169.254/latest/meta-data/", limits=InspectionLimits())
        self.assertEqual(result.pages, [])
        self.assertEqual(result.errors[0]["reason"], "address")
        self.assertIn("metadata", result.errors[0]["detail"])

    def test_non_html_landing_is_reported(self):
        result = inspect_site(
            f"{self.site.origin}/non-html",
            limits=limits_for(self.site.origin, max_pages=1, politeness_delay_seconds=0.0),
        )
        self.assertEqual(result.errors[0]["reason"], "non_html")


class TestRunnerDegradation(InspectionFixture):
    def test_deadline_stops_the_crawl(self):
        result = inspect_site(
            f"{self.site.origin}/",
            limits=limits_for(
                self.site.origin,
                max_pages=8,
                max_depth=2,
                deadline_seconds=1.0,
                politeness_delay_seconds=0.0,
                capture_screenshots=False,
                measure_mobile=False,
            ),
        )
        self.assertGreaterEqual(len(result.pages), 1)
        self.assertIn("deadline", result.limits_hit)
        self.assertLessEqual(len(result.pages), 8)
        self.assertNotIn("browser", {error["stage"] for error in result.errors})

    def test_one_bad_page_does_not_destroy_the_result(self):
        result = inspect_site(
            f"{self.site.origin}/js-shell",
            limits=limits_for(
                self.site.origin,
                max_pages=2,
                max_depth=0,
                politeness_delay_seconds=0.0,
                capture_screenshots=False,
                measure_mobile=False,
            ),
        )
        self.assertEqual(len(result.pages), 1)
        page = result.pages[0]
        self.assertTrue(page.ok)
        self.assertEqual(page.structure["rendering"]["value"], "js_shell")
        self.assertTrue(any(gap["reason"] == "js_only" for gap in page.unavailable))

    def test_missing_metadata_is_recorded_as_unavailable(self):
        result = inspect_site(
            f"{self.site.origin}/no-metadata",
            limits=limits_for(
                self.site.origin,
                max_pages=1,
                max_depth=0,
                politeness_delay_seconds=0.0,
                capture_screenshots=False,
                measure_mobile=False,
            ),
        )
        page = result.pages[0]
        fields = {gap["field"] for gap in page.unavailable}
        self.assertIn("identity.meta_description", fields)
        self.assertIn("identity.lang", fields)
        self.assertEqual(page.identity["title"]["value"], "No metadata")

    def test_max_pages_is_enforced(self):
        result = inspect_site(
            f"{self.site.origin}/",
            limits=limits_for(
                self.site.origin,
                max_pages=2,
                max_depth=2,
                politeness_delay_seconds=0.0,
                capture_screenshots=False,
                measure_mobile=False,
            ),
        )
        self.assertLessEqual(len(result.pages), 2)
        self.assertIn("pages", result.limits_hit)


class TestReporting(unittest.TestCase):
    def test_markdown_and_json_round_trip(self):
        from site_inspection.report import to_json, to_markdown

        result = inspect_site(
            "http://127.0.0.1:1/",
            limits=InspectionLimits(politeness_delay_seconds=0.0),
        )
        markdown = to_markdown(result)
        payload = to_json(result)
        self.assertIn("# Inspection:", markdown)
        self.assertIn("## Evidence integrity", markdown)
        self.assertIn("errors", payload)


if __name__ == "__main__":
    unittest.main(verbosity=2)
