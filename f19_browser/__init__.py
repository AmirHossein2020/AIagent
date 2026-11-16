"""F19 browser verification framework.

Drives a *generated* application the way a user does: a staged copy of the
project, its real Django API, its real Vite frontend, and a real browser.

Requirements: Playwright for Python (``pip install playwright``) and an already
installed Chromium-based browser (Edge or Chrome). No Playwright browser
download is needed: ``f19_browser.browser`` launches the system browser.

    python -m f19_browser.run --all     # verify every discovered project
    python -m f19_browser.report        # rebuild F19_BROWSER_TEST_REPORT.md
"""

from f19_browser.contracts import discover_projects, load_contract
from f19_browser.results import CaseResult, DomainResult

__all__ = ["discover_projects", "load_contract", "CaseResult", "DomainResult"]
