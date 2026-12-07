"""Small-step generation workflow: generate a stage, validate it, then repair."""

import re
import shutil

from agents.architecture import ArchitectureAgent
from agents.backend_generator import BackendGeneratorAgent
from agents.domain_generator import DomainTemplateGeneratorAgent
from agents.file_writer import FileWriterAgent
from agents.fixer import FixerAgent
from agents.frontend_generator import FrontendGeneratorAgent
from agents.frontend_runtime import app_source as render_app_source
from agents.frontend_shell import canonical_shell_errors
from agents.manager import ManagerAgent
from agents.planner import PlannerAgent
from agents.template_generator import TemplateGeneratorAgent
from agents.validator import ProjectValidatorAgent
from core.context_manager import ContextManager
from core.domain import (
    ArchitectureContractError,
    DomainContractError,
    bind_architecture,
    contract_from_plan,
)
from core.memory import ProjectMemory
from core.project_workspace import ProjectWorkspace
from core.requirements import normalize_requirements
from core.smoke import SmokeTester

IGNORED_ARTIFACTS = {"node_modules", "__pycache__", "dist", ".venv", "venv"}

NAVIGATION_CALL = re.compile(r"on(?:Click|Change)=\{[^}]*setActive\(")


def shell_replacement_reason(source, contract):
    """Why a model-authored App shell must be replaced, or ``""`` if it may stay.

    F20: reachability alone is not enough. A shell that stacks every page in one
    column, or that draws its own root and navigation instead of the shared
    ``main.app`` / ``nav.tabs`` shell, is replaced by the deterministic shell.
    ``agents.frontend_shell`` states the contract and detects every violation;
    the browser cases in ``f19_browser`` remain the authority on whether the
    rendered shell actually switches pages.
    """
    if len(getattr(contract, "resources", []) or []) < 2:
        # A single-resource app cannot hide a page behind a tab, and the shared
        # single-page template is the contract there.
        return ""
    problems = canonical_shell_errors(source, contract)
    if not problems:
        return ""
    return problems[0] if len(problems) == 1 else f"{problems[0]} (+{len(problems) - 1} more)"


def app_reaches_every_page(source, contract):
    """Whether a hand-written App shell can *show* every generated page.

    A shell that keeps an `active` resource but never changes it from a control
    renders one page and hides the rest: the app is generated, validated and
    still unusable. This predicate only answers the reachability question; the
    replacement policy also requires the canonical shell structure, see
    :func:`shell_replacement_reason`.
    """
    if len(contract.resources) < 2:
        return True
    if not all(f"<{resource.page_name}" in source for resource in contract.resources):
        return False
    if "setActive" not in source:
        # Every page is rendered at once, so nothing is hidden.
        return True
    return bool(NAVIGATION_CALL.search(source))


class Orchestrator:
    MAX_REPAIRS_PER_STAGE = 3
    MAX_SMOKE_REPAIRS = 1

    def __init__(self, ai=None):
        # The AI client is injected down the agent chain so a test or an
        # offline run can supply deterministic providers. With no argument each
        # agent builds the normal router, which constructs no provider until a
        # key (or explicit offline mode) is configured.
        self.validator = ProjectValidatorAgent()
        self.manager = ManagerAgent(ai=ai)
        self.planner = PlannerAgent()
        self.architecture = ArchitectureAgent(ai=ai)
        self.template_generator = TemplateGeneratorAgent()
        self.domain_template = DomainTemplateGeneratorAgent()
        self._contract = None
        self.backend_generator = BackendGeneratorAgent(ai=ai)
        self.frontend_generator = FrontendGeneratorAgent(ai=ai)
        self.writer = FileWriterAgent()
        self.memory = ProjectMemory()
        self.fixer = FixerAgent(ai=ai)
        self.smoke_tester = SmokeTester()

    @staticmethod
    def _validation_target(error):
        """Return the file a repair should rewrite, or None."""
        match = re.match(r"\[([^\]]+)\]\s*(.*)", error or "", re.S)
        if not match:
            return None
        scope, body = match.group(1), match.group(2)
        if scope.endswith(("requirements.txt", ".py", ".js", ".jsx", ".json")):
            return scope
        if scope == "contract":
            if "api.js" in body:
                return "frontend/src/api.js"
            if "appConfig.js" in body:
                return "frontend/src/appConfig.js"
            if "App.jsx" in body:
                return "frontend/src/App.jsx"
            return None
        if scope == "conformance":
            if "App.jsx" in body:
                return "frontend/src/App.jsx"
            if "api.js" in body:
                return "frontend/src/api.js"
            return None
        if scope == "frontend/build":
            return ProjectValidatorAgent.frontend_source_from_error(body)
        return None

    def _has_backend(self):
        return bool(getattr(self._blueprint, "backend_files", None))

    def _runtime_tester(self):
        """Return the runtime smoke tester, creating the default lazily."""
        tester = getattr(self, "smoke_tester", None)
        if tester is None:
            tester = self.smoke_tester = SmokeTester()
        return tester

    def _contract_targets(self, targets):
        if self._has_backend() and getattr(self._blueprint, "frontend_files", None):
            return tuple(set(targets) | {"backend", "frontend"})
        return tuple(targets)

    def _repair_stage(self, workspace, context, project_description, targets):
        seen_errors = {}
        for _ in range(self.MAX_REPAIRS_PER_STAGE):
            if self.validator.validate(workspace.root, targets, self._resource, contract=self._contract):
                return True
            error = self.validator.last_error or "Unknown validation failure"
            error_class = self.validator.classify_error(error)
            print(f"Validation failure [{error_class}]: {error}")
            seen_errors[error] = seen_errors.get(error, 0) + 1
            if seen_errors[error] >= 2:
                print("The same validation error occurred twice; stopping this repair strategy.")
                return False
            target_path = self._validation_target(error)
            if target_path and target_path.endswith("requirements.txt"):
                path = workspace.root / target_path
                try:
                    content = normalize_requirements(path.read_text(encoding="utf-8"))
                except (OSError, ValueError) as repair_error:
                    print(f"Deterministic requirements repair failed: {repair_error}")
                    return False
                if not self.writer.write(workspace, target_path, content):
                    return False
                context.update(target_path, content)
                continue
            # Infrastructure and dependency errors are deterministic; an LLM
            # cannot safely invent package names or toolchain fixes.
            if error_class in {"DEPENDENCY_ERROR", "PACKAGE_JSON_ERROR", "MIGRATION_ERROR"}:
                print(f"No safe model repair for {error_class}.")
                return False
            if target_path == "frontend/src/App.jsx" and self._contract is not None:
                # The shell is never model-repaired: a repair that re-invents
                # the root or the tab row is exactly what F20 forbids. Write
                # the deterministic shell and let validation judge it.
                shell = render_app_source(self._contract)
                if not self.writer.write(workspace, "frontend/src/App.jsx", shell):
                    return False
                print("Repaired the App shell with the deterministic canonical shell.")
                context.update("frontend/src/App.jsx", shell)
                continue
            fix = self.fixer.fix(error, project_description, context.get_context(target_path or ""), target_path=target_path)
            if not fix or not self.writer.write(workspace, fix["path"], fix["content"]):
                print("Fixer could not produce a safe repair.")
                return False
            context.update(fix["path"], fix["content"])
        return self.validator.validate(workspace.root, targets, self._resource, contract=self._contract)

    # ------------------------------------------------------------ rollback
    @staticmethod
    def _generated_files(root):
        for area in ("backend", "frontend/src"):
            base = root / area
            if not base.exists():
                continue
            for path in base.rglob("*"):
                if not path.is_file():
                    continue
                if any(part in IGNORED_ARTIFACTS for part in path.parts):
                    continue
                if path.name.endswith(".pyc") or path.name == "db.sqlite3":
                    continue
                yield path

    @staticmethod
    def _editable_files(root):
        for name in ("package.json", "index.html", "vite.config.js"):
            path = root / "frontend" / name
            if path.is_file():
                yield path

    def _snapshot(self, workspace):
        root = workspace.root
        snapshot = {}
        for path in list(self._generated_files(root)) + list(self._editable_files(root)):
            snapshot[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8", errors="ignore")
        return snapshot

    def _restore(self, workspace, snapshot):
        """Return the workspace to the last validated deterministic state."""
        root = workspace.root
        for path in list(self._generated_files(root)) + list(self._editable_files(root)):
            relative = path.relative_to(root).as_posix()
            if relative not in snapshot:
                path.unlink()
        for relative, content in snapshot.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        print("Restored the validated deterministic scaffold.")

    def _repair_runtime_failure(self, workspace, context, project_description, plan, final_targets, result):
        """Bounded runtime repair; an identical failure is never retried."""
        seen = set()
        rerun = result
        for attempt in range(1, self.MAX_SMOKE_REPAIRS + 1):
            target = rerun.repair_target
            if not target or not target.endswith((".py", ".js", ".jsx")):
                print("No source file is attributable to this runtime failure; no repair attempted.")
                return None
            # A 4xx on a create/update means the smoke harness's own payload was
            # rejected. Patching application code to accept an invented value
            # hides the mismatch instead of fixing it, so no repair is attempted.
            if re.search(r"api (?:create|partial update|replace update).*-> 4\d\d", rerun.last_error):
                print("Runtime failure is an input-validation response to the smoke payload; "
                      "no application-code repair attempted.")
                return None
            signature = (target, rerun.last_error)
            if signature in seen:
                print("The identical runtime failure repeated; no further repair attempted.")
                return None
            seen.add(signature)
            print(f"Attempting runtime repair {attempt}/{self.MAX_SMOKE_REPAIRS} for {target}...")
            fix = self.fixer.fix(
                rerun.last_error,
                project_description,
                context.get_context(target),
                target_path=target,
            )
            if not fix or not self.writer.write(workspace, fix["path"], fix["content"]):
                print("Runtime repair did not produce a safe file.")
                return None
            context.update(fix["path"], fix["content"])
            if not self.validator.validate(
                workspace.root, final_targets, plan["resource"], contract=getattr(self, "_contract", None)
            ):
                print(f"Runtime repair broke validation: {self.validator.last_error}")
                return None
            rerun = self._runtime_tester().run(workspace.root, plan)
            print(rerun.report())
            if rerun.ok:
                return rerun
        return None

    # ---------------------------------------------------------------- pipeline
    @staticmethod
    def _stage_failed(stage, error):
        """Report an infrastructure failure as a classified, non-crashing result."""
        category = getattr(error, "category", type(error).__name__)
        print(f"Generation failed at stage '{stage}' [{category}]: {error}")
        print("Project generation did NOT complete successfully.")
        return False

    def build_website(self, request):
        """Delegate a reference-URL request to the B2.2 static pipeline.

        The pipeline owns inspection, the plan, semantics, the gate, staged
        generation and atomic publication; this method only projects the
        structured result onto the historical ``bool`` return value. There is no
        fallback to CRUD generation, and a blocked, refused or failed run
        publishes nothing.
        """
        from pathlib import Path

        from site_pipeline import ReconstructionConfig, reconstruct_website

        slug = request.domain.replace(":", "_") or "reference"
        config = ReconstructionConfig(output_dir=Path("f23_audit") / slug)
        result = reconstruct_website(request, config=config, log=print)
        for line in result.console_lines():
            print(line)
        return result.ok

    def build_project(self, project_description):
        from core.website_request import parse_website_request

        website = parse_website_request(project_description)
        if website is not None:
            return self.build_website(website)
        try:
            plan = self.manager.plan_project(project_description)
        except Exception as error:  # noqa: BLE001 - provider outages must not crash the CLI
            return self._stage_failed("planner", error)
        try:
            architecture = self.architecture.design(plan)
        except (ArchitectureContractError, DomainContractError) as error:
            print(f"Architecture rejected: {error}")
            print("Project generation did NOT complete successfully.")
            return False
        except Exception as error:  # noqa: BLE001 - provider outage
            return self._stage_failed("architect", error)
        try:
            contract = bind_architecture(contract_from_plan(plan), architecture)
        except (DomainContractError, ArchitectureContractError) as error:
            print(f"Domain contract rejected: {error}")
            print("Project generation did NOT complete successfully.")
            return False
        # The contract is the single source of truth from here on: the
        # blueprint, the scaffold, validation and the runtime smoke test all
        # consume this same object.
        self._contract = contract
        plan["resources"] = contract.to_plan()
        plan["resource"] = contract.resource
        print(f"Project type: {plan['project_type']} (resources: {', '.join(contract.names())})")
        if plan.get("dropped_scope"):
            print("Out-of-scope planner work dropped: " + "; ".join(plan["dropped_scope"][:2]))
        # Architecture validation guarantees this equality before any writes.
        workspace = ProjectWorkspace(plan["project_name"])
        context = ContextManager(workspace)
        context.load_workspace()
        self.memory.set_project(plan)
        self.memory.remember("architecture", architecture)
        blueprint, tasks = self.planner.create_blueprint(plan)
        self._blueprint = blueprint
        self._resource = plan["resource"]

        backend_requested = bool(blueprint.backend_files)
        frontend_requested = bool(blueprint.frontend_files)
        self.template_generator.generate_docs(workspace, plan)

        if backend_requested:
            self.domain_template.generate_backend(workspace, contract)
            context.load_workspace()
            # Validate the deterministic backend before any model-generated UI.
            if not self._repair_stage(workspace, context, project_description, ("backend",)):
                print(f"Backend template failed validation: {self.validator.last_error}")
                return False
        if frontend_requested:
            self.template_generator.generate_react(workspace)
            if plan.get("scaffold", "crud") == "crud" and plan["project_type"] == "full_stack":
                self.domain_template.generate_frontend(workspace, contract)
            else:
                self.template_generator.generate_react_app(
                    workspace,
                    plan["resource"],
                    full_stack=backend_requested,
                    crud=plan.get("scaffold", "crud") == "crud",
                )
            context.load_workspace()
            targets = ("frontend", "backend") if backend_requested else ("frontend",)
            print("Starting frontend validation...")
            if not self._repair_stage(workspace, context, project_description, targets):
                print(f"Frontend template failed validation: {self.validator.last_error}")
                return False

        snapshot = self._snapshot(workspace)
        generators = {"backend": self.backend_generator, "frontend": self.frontend_generator}
        stages = {}
        for task in tasks:
            stages.setdefault(task.stage, []).append(task)
        print(f"Planned generation tasks: {len(tasks)}")
        for stage, stage_tasks in stages.items():
            print(f"\nStarting generation stage: {stage} ({len(stage_tasks)} task(s))")
            for task in stage_tasks:
                print(f"Calling {task.agent} generator for {task.file_path}...")
                result = generators[task.agent].generate(
                    project_description,
                    task.file_path,
                    self.memory,
                    context.get_context(task.file_path),
                    plan["resource"],
                    getattr(self, "_contract", None),
                )
                print(f"{task.agent} generator returned {'a result' if result else 'no result'}.")
                if not result or not self.writer.write(workspace, result.get("path", ""), result.get("content", "")):
                    print(f"Generation failed safely for {task.file_path}; keeping the deterministic scaffold.")
                    self._restore(workspace, snapshot)
                    context.refresh()
                    break
                context.update(result["path"], result["content"])
                self.memory.save_file(result["path"], result["content"])
                if result.get("path") == "frontend/src/App.jsx":
                    reason = shell_replacement_reason(result["content"], contract)
                    if reason:
                        # A non-canonical shell is not repairable by another
                        # model attempt: the deterministic shell is the contract.
                        shell = render_app_source(contract)
                        if self.writer.write(workspace, "frontend/src/App.jsx", shell):
                            print(f"The generated App shell is not canonical ({reason}); using the deterministic shell.")
                            context.update("frontend/src/App.jsx", shell)
                            self.memory.save_file("frontend/src/App.jsx", shell)
            targets = ("backend",) if stage.startswith("backend") else ("frontend",)
            targets = self._contract_targets(targets)
            print(f"Starting validation after {stage}: {', '.join(sorted(targets))}...")
            if not self._repair_stage(workspace, context, project_description, targets):
                print(f"Stage failed validation: {stage}: {self.validator.last_error}")
                print("Falling back to the validated deterministic scaffold for this stage.")
                self._restore(workspace, snapshot)
                context.refresh()
                if not self._repair_stage(workspace, context, project_description, targets):
                    print(f"Scaffold could not be validated either: {self.validator.last_error}")
                    return False

        final_targets = tuple(target for target in ("backend", "frontend") if getattr(blueprint, f"{target}_files"))
        print("Starting final project validation...")
        if not self.validator.validate(
            workspace.root, final_targets, plan["resource"], contract=contract
        ):
            print(f"Project generation failed final validation: {self.validator.last_error}")
            return False
        print("Static validation and plan conformance passed.")

        # Static validation and builds are done. Only now do we prove that the
        # generated applications actually run and talk to each other.
        print("Starting runtime integration smoke test...")
        runtime = self._runtime_tester().run(workspace.root, plan)
        print(runtime.report())
        if not runtime.ok:
            print(f"Runtime integration failed: {runtime.last_error}")
            repaired = self._repair_runtime_failure(
                workspace, context, project_description, plan, final_targets, runtime
            )
            if repaired is None or not repaired.ok:
                print("Project generation did NOT complete successfully.")
                return False
            runtime = repaired

        if backend_requested:
            self._clean_backend_artifacts(workspace)
        backend_state = "passed" if "backend" in final_targets else "skipped"
        frontend_state = "passed" if "frontend" in final_targets else "skipped"
        planned_domain = bool(plan.get("domain_planned", True))
        resources = len(contract.resources)
        fields = sum(len(resource.fields) for resource in contract.resources)
        if planned_domain:
            print("Project generation completed successfully (READY).")
            print(f"Plan conformance: passed ({resources} resource(s), {fields} field(s))")
        else:
            print("Project generation completed PARTIAL: the planner returned no domain contract,")
            print(f"so the domain was inferred from the request ({resources} resource(s), {fields} field(s)).")
            print("Plan conformance: PARTIAL (cannot be proven against an unplanned domain)")
        print(f"Project type: {plan['project_type']}")
        print(f"Domain contract: {', '.join(contract.names())}")
        print(f"Static validation: backend {backend_state}, frontend {frontend_state}")
        print(f"Runtime integration: {runtime.summary()}")
        print(f"Output: {workspace.root.resolve()}")
        return True

    @staticmethod
    def _clean_backend_artifacts(workspace):
        """Remove local runtime artifacts, never generated source."""
        backend = workspace.root / "backend"
        for name in ("db.sqlite3",):
            target = backend / name
            if target.exists():
                target.unlink()
        for cache in backend.rglob("__pycache__"):
            if cache.is_dir():
                shutil.rmtree(cache, ignore_errors=True)
