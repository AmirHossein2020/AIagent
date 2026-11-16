"""Website-inspired generation: understand a reference, then build something new.

Phase 6 of the URL-to-application capability. Phase 1-3 record what a public website
is; Phase 4 turns that into a WebsitePlan; Phase 5 renders that plan faithfully. This
package reads the same plan and produces a *different* website of the same kind: its
own brand, copy, palette, components and client-side behaviour.

    from website_inspired import build_brief, generate_project, verify_project

    plan = json.load(open("f23_audit/books.toscrape.com/plan/website_plan.json"))
    brief = build_brief(plan)              # reference understanding + new site design
    project = generate_project(brief=brief)  # writes output/<brand name>
    report = verify_project(project)         # Chromium evidence, desktop + mobile

Nothing here changes the natural-language generation path, and nothing here mutates
the Phase 1-5 evidence model: the brief *adds* interpretation on top of it.
"""

from website_inspired.brief import (
    BRIEF_VERSION,
    build_brief,
    classify,
    to_markdown,
    validate_brief,
)
from website_inspired.frontend import frontend_files, route_map
from website_inspired.generate import (
    GenerationError,
    InspiredProject,
    check_project,
    generate_project,
    load_plan,
    write_artifacts,
)
from website_inspired.verify import verify_project

__all__ = [
    "BRIEF_VERSION",
    "GenerationError",
    "InspiredProject",
    "build_brief",
    "check_project",
    "classify",
    "frontend_files",
    "generate_project",
    "load_plan",
    "route_map",
    "to_markdown",
    "validate_brief",
    "verify_project",
    "write_artifacts",
]
