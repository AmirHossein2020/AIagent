"""B2.3.6 test-only live inspection of the controlled fixture site.

The inspector refuses loopback and private addresses by default; that refusal is
the SSRF protection and it stays untouched. This module is the *only* place that
opts into loopback, and it does so through the existing ``AddressPolicy`` switches
that were designed for local fixtures (the CLI's ``--allow-local-fixture`` uses the
same policy). Production code paths never import it.

What it gives a test is a genuine Phase 1 inspection artifact: the fixture is
crawled over real HTTP by the normal inspector, with the normal limits, robot rules,
redirect validation and evidence extraction. The resulting ``inspection.json`` is
then fed to the URL intake exactly as a public URL's inspection would be, so the
specification, plan, semantics, decision and contract are derived from fresh
observations rather than from a recorded plan.
"""

from pathlib import Path

from site_inspection.limits import InspectionLimits
from site_inspection.report import write_artifacts
from site_inspection.runner import inspect_site
from site_inspection.urls import AddressPolicy


def fixture_policy():
    """The test-only address policy. Kept separate so a test can assert it."""
    return AddressPolicy(allow_loopback=True, allow_private=True)


def inspect_fixture(site, directory, *, max_pages=4, max_depth=1, timeout=120.0):
    """Crawl the running fixture and return ``(inspection_json_path, result)``."""
    directory = Path(directory)
    inspection_dir = directory / "inspection"
    result = inspect_site(
        site.base_url,
        limits=InspectionLimits(
            max_pages=max_pages,
            max_depth=max_depth,
            deadline_seconds=timeout,
            measure_mobile=False,
            capture_screenshots=False,
            address_policy=fixture_policy(),
        ),
        artifacts_dir=inspection_dir,
        log=lambda message: None,
    )
    json_path, _markdown = write_artifacts(result, inspection_dir)
    return Path(json_path), result


__all__ = ["fixture_policy", "inspect_fixture"]
