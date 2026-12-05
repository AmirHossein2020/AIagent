"""Generate, build and serve a new website from a reference WebsitePlan.

Phase 5 generated a faithful *reconstruction*: the evidence, rendered. Phase 6
generates an independent *interpretation*: a new brand in the same category, with its
own content, palette and components.

    python -m website_inspired https://books.toscrape.com/ --out f23_audit/books --build

The pipeline is:

    URL or plan.json
      -> site_inspection / site_spec / website_plan   (unchanged Phase 1-4 stages)
      -> website_inspired.brief                       (understand, then decide)
      -> TemplateGeneratorAgent + FileWriterAgent     (React/Vite infrastructure)
      -> website_inspired.frontend                    (the new site itself)
      -> npm install / npm run build / Vite           (reused from Phase 5)

Generation is deterministic: the same plan always produces byte-identical files, so a
claim about a generated site can be re-checked by generating it again.
"""

import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from agents.file_writer import FileWriterAgent
from agents.template_generator import TemplateGeneratorAgent
from core.project_workspace import ProjectWorkspace
from website_inspired import frontend
from website_inspired.brief import BRIEF_VERSION, build_brief, validate_brief
from website_inspired.frontend import component_name, page_file
from website_plan.generate import (
    BuildResult,
    build_frontend,
    install_dependencies,
    serve_build,
    serve_frontend,
)
from website_plan.validator import validate_plan

INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
DEFAULT_OUTPUT_ROOT = "output"


class GenerationError(RuntimeError):
    """The brief cannot be generated, or the generated site fails its own checks."""


@dataclass
class InspiredProject:
    root: Path
    brief: dict
    plan: dict = field(default_factory=dict)
    files: list = field(default_factory=list)
    install_result: BuildResult = None
    build_result: BuildResult = None

    @property
    def frontend(self):
        return self.root / "frontend"

    @property
    def dist(self):
        return self.frontend / "dist"

    @property
    def routes(self):
        return frontend.route_map(self.brief)

    @property
    def page_components(self):
        return {page["id"]: component_name(page["id"]) for page in self.brief["site"]["pages"]}

    @property
    def category(self):
        return (self.brief.get("category") or {}).get("value", "")

    def to_dict(self):
        site = self.brief.get("site") or {}
        brand = self.brief.get("brand") or {}
        reference = self.brief.get("reference") or {}
        return {
            "root": self.root.as_posix(),
            "brief_id": self.brief.get("brief_id", ""),
            "brief_version": self.brief.get("brief_version", ""),
            "brand": brand.get("name", ""),
            "category": self.category,
            "category_confidence": (self.brief.get("category") or {}).get("confidence"),
            "source_url": reference.get("url", ""),
            "routes": self.routes,
            "page_components": self.page_components,
            "files": list(self.files),
            "nav": site.get("nav") or [],
            "workflows": [
                {"name": workflow["name"], "status": workflow["status"], "implemented_as": workflow["implemented_as"]}
                for workflow in reference.get("workflows") or []
            ],
            "install": self.install_result.to_dict() if self.install_result else None,
            "build": self.build_result.to_dict() if self.build_result else None,
        }


def _safe_project_name(brief, project_name=None):
    brand = (brief.get("brand") or {}).get("name", "New Website")
    name = str(project_name or brand)
    # "&" is legal in a folder name but not in the shell command that builds it.
    name = name.replace("&", " and ")
    name = INVALID_NAME.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    return name[:80] or "New Website"


def _readme(brief):
    brand = brief.get("brand") or {}
    site = brief.get("site") or {}
    reference = brief.get("reference") or {}
    category = brief.get("category") or {}
    lines = [
        f"# {brand.get('name')}",
        "",
        f"{brand.get('description', '')}",
        "",
        f"- category: **{category.get('label', '')}** (inferred, confidence {category.get('confidence')})",
        f"- brief: `{brief.get('brief_id')}` · version `{brief.get('brief_version')}`",
        f"- pages: {len(site.get('pages') or [])}",
        f"- inspired by the structure of: `{reference.get('url')}` (no content, brand or asset shared)",
        "",
        "## Routes",
        "",
    ]
    for page in site.get("pages") or []:
        lines.append(f"- `{page['route']}` — {page['title']}")
    lines += [
        "",
        "## What works",
        "",
    ]
    for workflow in reference.get("workflows") or []:
        if workflow.get("status") == "implemented":
            lines.append(f"- **{workflow['name']}** — {workflow['implemented_as']}")
    lines += [
        "",
        "Everything interactive runs in the browser: search and filters match the site's own",
        "data, sorting reorders it, the bag and the reading list live in component state, and",
        "forms validate locally. There is no API, no account and no payment integration.",
        "",
        "## Run",
        "",
        "```",
        "cd frontend",
        "npm install",
        "npm run dev",
        "```",
        "",
        "Routes are hash routes: `/#/catalogue/` renders the page declared at `/catalogue/`.",
        "",
        "## Provenance",
        "",
        "See `website_brief.json`: it records which facts about the reference were observed,",
        "which were inferred (with their confidence), which workflows the reference exposed,",
        "and which decisions were made for this new site. The reference's text, name, logo,",
        "images and fonts are not used anywhere in this project.",
        "",
        "## Sample content",
        "",
    ]
    for note in (site.get("disclaimers") or {}).values():
        lines.append(f"- {note}")
    lines.append("")
    return "\n".join(lines)


def generate_project(plan=None, brief=None, project_name=None, output_root=DEFAULT_OUTPUT_ROOT, check=True):
    """Write a runnable, independent site for ``plan`` (or an existing ``brief``)."""
    if brief is None:
        if not isinstance(plan, dict):
            raise GenerationError("a website plan or a generation brief is required")
        report = validate_plan(plan)
        if not report.ok:
            first = report.errors[0]
            raise GenerationError(
                f"the website plan does not validate ({first.code} at {first.path}: {first.message})"
            )
        brief = build_brief(plan)
    problems = validate_brief(brief, plan)
    if problems:
        raise GenerationError("the generation brief is not usable: " + "; ".join(problems))

    name = _safe_project_name(brief, project_name)
    workspace = ProjectWorkspace(name, base=output_root)
    template = TemplateGeneratorAgent()
    writer = FileWriterAgent()

    # Same React/Vite infrastructure every generated project uses; only the
    # application is replaced.
    template.generate_react(workspace)
    written = []
    for relative, content in frontend.frontend_files(brief).items():
        if not writer.write(workspace, relative, content):
            raise GenerationError(f"could not write {relative}")
        written.append(relative)

    workspace.write_file("README.md", _readme(brief))
    workspace.write_file("website_brief.json", json.dumps(brief, indent=2, ensure_ascii=False))
    written += ["README.md", "website_brief.json"]

    project = InspiredProject(
        root=workspace.root,
        brief=brief,
        plan=plan or {},
        files=sorted(written),
    )
    if check:
        found = check_project(project)
        if found:
            raise GenerationError("generated site failed its own checks: " + "; ".join(found))
    return project


def site_data(project):
    """Read the ``SITE`` object back out of the generated ``site.js``."""
    source = (project.frontend / "src" / "site.js").read_text(encoding="utf-8")
    marker = "export const SITE = "
    start = source.index(marker) + len(marker)
    end = source.index("\n\nexport function pageForRoute", start)
    return json.loads(source[start:end].rstrip().rstrip(";"))


def _sources(project):
    src = project.frontend / "src"
    for path in sorted(src.rglob("*")):
        if path.is_file() and path.suffix in {".js", ".jsx", ".css"}:
            yield path.relative_to(project.frontend).as_posix(), path.read_text(encoding="utf-8", errors="replace")


def check_project(project):
    """Every promise the brief makes, checked against the generated files."""
    problems = []
    brief = project.brief
    pages = brief["site"]["pages"]
    required = {
        "frontend/index.html": "index",
        "frontend/src/App.jsx": "App",
        "frontend/src/App.css": "App.css",
        "frontend/src/site.js": "site",
        "frontend/src/components/Section.jsx": "Section",
        "frontend/src/pages/NotFoundPage.jsx": "NotFoundPage",
    }
    for relative in required:
        if not (project.root / relative).exists():
            problems.append(f"missing {relative}")
    if problems:
        return problems

    app_source = (project.frontend / "src" / "App.jsx").read_text(encoding="utf-8")
    section_source = (project.frontend / "src" / "components" / "Section.jsx").read_text(encoding="utf-8")
    header_source = (project.frontend / "src" / "components" / "SiteHeader.jsx").read_text(encoding="utf-8")

    try:
        payload = site_data(project)
    except (ValueError, json.JSONDecodeError) as error:
        return [f"site.js does not contain a parsable SITE object: {error}"]

    planned = frontend.route_map(brief)
    rendered = {page.get("route", ""): page.get("id", "") for page in payload.get("pages") or []}
    if rendered != planned:
        problems.append(f"site.js declares routes {rendered}, the brief declares {planned}")

    kinds = {
        section.get("kind")
        for page in pages
        for section in page.get("sections") or []
    }
    for kind in sorted(kinds):
        if not re.search(rf"^\s*{kind}:", section_source, re.MULTILINE):
            problems.append(f"Section.jsx has no renderer registered for the {kind!r} kind")
    for page in pages:
        component = component_name(page["id"])
        target = project.root / page_file(page["id"])
        if not target.exists():
            problems.append(f"page {page['id']!r} has no component at {page_file(page['id'])}")
        if f'"{page["id"]}": {component}' not in app_source:
            problems.append(f"App.jsx does not render page {page['id']!r}")
        sections = page.get("sections") or []
        if not sections:
            problems.append(f"page {page['route']} has no sections")
        body = sum(len(str(section)) for section in sections)
        if body < 400:
            problems.append(f"page {page['route']} carries only {body} characters of content")

    for item in brief["site"]["nav"]:
        if item["route"] not in planned:
            problems.append(f"navigation names {item['route']!r}, which is not a page")
    if "SITE.nav.map" not in header_source:
        problems.append("the header does not render the brief's navigation")
    if "aria-expanded" not in header_source:
        problems.append("the header has no accessible mobile menu state")

    # Independence: no reference asset, no remote request, no shell around the source.
    for relative, source in _sources(project):
        lowered = source.lower()
        if "<iframe" in lowered:
            problems.append(f"{relative} contains an iframe")
        if re.search(r"\bfetch\s*\(", source) or "XMLHttpRequest" in source:
            problems.append(f"{relative} contains a network client but the site has no API")
        if relative == "src/site.js":
            # The data module is allowed to carry the attribution URL as a string, but
            # only as data: no tag, no import and no src attribute may use it.
            if re.search(r"(src|href)\s*[:=]\s*\"https?://", source):
                problems.append("site.js turns the reference URL into a resource reference")
            continue
        urls = re.findall(r"https?://[^\s\"'`)]+", source)
        if urls:
            problems.append(f"{relative} contains a remote URL: {urls[:2]}")

    # Content quality: no template filler, and sample content is labelled.
    blob = json.dumps(payload, ensure_ascii=False).lower()
    for filler in ("lorem ipsum", "your text here", "content goes here", "placeholder text", "todo:", "xxx"):
        if filler in blob:
            problems.append(f"the site data contains placeholder filler {filler!r}")
    for page in pages:
        for section in page.get("sections") or []:
            if section.get("kind") == "quotes" and not section.get("disclaimer"):
                problems.append(f"page {page['route']} shows quotes without a sample-content label")
            if section.get("kind") == "products" and not (brief["site"]["disclaimers"] or {}).get("sample"):
                problems.append(f"page {page['route']} shows a catalogue without a sample-data label")

    # The design system has to be legible before it is rendered.
    contrast = (brief.get("design") or {}).get("contrast") or {}
    for key, minimum in (
        ("ink_on_surface", 4.5),
        ("muted_on_surface", 4.5),
        ("accent_text_on_surface", 4.5),
        ("on_accent_on_accent", 4.5),
    ):
        if float(contrast.get(key) or 0) < minimum:
            problems.append(f"{key} is {contrast.get(key)}, below {minimum}:1")

    css = (project.frontend / "src" / "App.css").read_text(encoding="utf-8")
    for name in ("--color-ink", "--color-surface", "--color-accent", "--color-accent-text", "--color-on-accent"):
        if name not in css:
            problems.append(f"App.css does not use the {name} token")
    return problems


# ---------------------------------------------------------------- plan loading
def load_plan(source, artifacts_dir=None, max_pages=8, max_depth=1, timeout=120.0, log=lambda message: None):
    """A validated WebsitePlan from a URL, a specification, an inspection or a plan.

    Neither the inspector nor the specification builder is re-implemented here: a URL
    goes through the same Phase 1-4 stages ``python -m website_plan`` uses.
    """
    from site_inspection.limits import InspectionLimits
    from site_inspection.report import write_artifacts as write_inspection_artifacts
    from site_inspection.runner import inspect_site
    from site_spec import build_spec, validate_spec
    from website_plan.adapter import adapt

    text = str(source).strip()
    if text.startswith(("http://", "https://")):
        out = Path(artifacts_dir or (Path("f23_audit") / re.sub(r"[^A-Za-z0-9.]+", "-", text.split("//")[1])[:40]))
        inspection_dir = out / "inspection"
        log(f"inspecting {text} ...")
        result = inspect_site(
            text,
            limits=InspectionLimits(max_pages=max_pages, max_depth=max_depth, deadline_seconds=timeout),
            artifacts_dir=inspection_dir,
            log=lambda message: None,
        )
        json_path, _markdown = write_inspection_artifacts(result, inspection_dir)
        inspection = json.loads(Path(json_path).read_text(encoding="utf-8"))
        spec = build_spec(inspection, artifacts=[str(json_path)])
    else:
        path = Path(text)
        if not path.exists():
            raise GenerationError(f"input not found: {text}")
        document = json.loads(path.read_text(encoding="utf-8"))
        if "plan_version" in document:
            return document
        if "spec_version" in document:
            spec = document
        elif "inspection_version" in document:
            spec = build_spec(document, artifacts=[str(path)])
        else:
            raise GenerationError(f"{text} is not a website plan, specification or inspection")

    spec_report = validate_spec(spec)
    if not spec_report.ok:
        first = spec_report.errors[0]
        raise GenerationError(f"the specification does not validate ({first.code} at {first.path}: {first.message})")
    if artifacts_dir and text.startswith(("http://", "https://")):
        from site_spec.report import write_artifacts as write_spec_artifacts

        write_spec_artifacts(spec, spec_report, Path(artifacts_dir) / "spec", str(Path(artifacts_dir) / "inspection" / "inspection.json"))
    plan = adapt(spec)
    report = validate_plan(plan, spec)
    if not report.ok:
        first = report.errors[0]
        raise GenerationError(f"the plan does not validate ({first.code} at {first.path}: {first.message})")
    return plan


def write_artifacts(brief, out_dir, plan_path=""):
    """Write ``website_brief.json`` and ``website_brief.md`` next to the plan."""
    from website_inspired.brief import to_markdown

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "website_brief.json"
    markdown_path = out / "website_brief.md"
    payload = dict(brief)
    if plan_path:
        payload["source"] = dict(payload.get("source") or {}, plan_path=str(plan_path))
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    markdown_path.write_text(to_markdown(brief), encoding="utf-8")
    return str(json_path), str(markdown_path)


__all__ = [
    "BRIEF_VERSION",
    "GenerationError",
    "InspiredProject",
    "build_frontend",
    "check_project",
    "generate_project",
    "install_dependencies",
    "load_plan",
    "serve_build",
    "serve_frontend",
    "site_data",
    "write_artifacts",
]
