"""Small-step generation workflow: generate a stage, validate it, then repair."""

from agents.architecture import ArchitectureAgent
from agents.backend_generator import BackendGeneratorAgent
from agents.file_writer import FileWriterAgent
from agents.fixer import FixerAgent
from agents.frontend_generator import FrontendGeneratorAgent
from agents.manager import ManagerAgent
from agents.planner import PlannerAgent
from agents.template_generator import TemplateGeneratorAgent
from agents.validator import ProjectValidatorAgent
from core.context_manager import ContextManager
from core.memory import ProjectMemory
from core.project_workspace import ProjectWorkspace
from core.requirements import normalize_requirements


class Orchestrator:
    MAX_REPAIRS_PER_STAGE = 3

    def __init__(self):
        self.validator = ProjectValidatorAgent()
        self.manager = ManagerAgent()
        self.planner = PlannerAgent()
        self.architecture = ArchitectureAgent()
        self.template_generator = TemplateGeneratorAgent()
        self.backend_generator = BackendGeneratorAgent()
        self.frontend_generator = FrontendGeneratorAgent()
        self.writer = FileWriterAgent()
        self.memory = ProjectMemory()
        self.fixer = FixerAgent()

    @staticmethod
    def _validation_target(error):
        if error.startswith("[") and "]" in error:
            target = error[1:error.index("]")]
            if target.endswith("requirements.txt"):
                return target
            if target.endswith((".py", ".js", ".jsx", ".json")):
                return target
        return None

    def _repair_stage(self, workspace, context, project_description, targets):
        seen_errors = {}
        for _ in range(self.MAX_REPAIRS_PER_STAGE):
            if self.validator.validate(workspace.root, targets):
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
            if error_class in {"DEPENDENCY_ERROR", "PACKAGE_JSON_ERROR"}:
                print(f"No safe model repair for {error_class}.")
                return False
            fix = self.fixer.fix(error, project_description, context.get_context(target_path or ""), target_path=target_path)
            if not fix or not self.writer.write(workspace, fix["path"], fix["content"]):
                print("Fixer could not produce a safe repair.")
                return False
            context.update(fix["path"], fix["content"])
        return self.validator.validate(workspace.root, targets)

    def build_project(self, project_description):
        plan = self.manager.plan_project(project_description)
        architecture = self.architecture.design(plan)
        # Architecture validation guarantees this equality before any writes.
        workspace = ProjectWorkspace(plan["project_name"])
        context = ContextManager(workspace)
        context.load_workspace()
        self.memory.set_project(plan)
        self.memory.remember("architecture", architecture)
        blueprint, tasks = self.planner.create_blueprint(plan)
        if blueprint.backend_files:
            self.template_generator.generate(workspace, plan["resource"])
            context.load_workspace()
            # Validate the deterministic backend before any model-generated UI.
            if not self._repair_stage(workspace, context, project_description, ("backend",)):
                print(f"Backend template failed validation: {self.validator.last_error}")
                return False
        if blueprint.frontend_files:
            self.template_generator.generate_react(workspace)
            context.load_workspace()
            print("Starting frontend validation...")
            # The small React Todo scaffold is deterministic; build it before
            # attempting any optional model-driven extension tasks.
            if not self._repair_stage(workspace, context, project_description, ("frontend",)):
                print(f"Frontend template failed validation: {self.validator.last_error}")
                return False

        generators = {"backend": self.backend_generator, "frontend": self.frontend_generator}
        stages = {}
        for task in tasks:
            stages.setdefault(task.stage, []).append(task)
        print(f"Planned generation tasks: {len(tasks)}")
        for stage, stage_tasks in stages.items():
            print(f"\nStarting generation stage: {stage} ({len(stage_tasks)} task(s))")
            for task in stage_tasks:
                print(f"Calling {task.agent} generator for {task.file_path}...")
                result = generators[task.agent].generate(project_description, task.file_path, self.memory, context.get_context(task.file_path))
                print(f"{task.agent} generator returned {'a result' if result else 'no result'}.")
                if not result or not self.writer.write(workspace, result.get("path", ""), result.get("content", "")):
                    print(f"Generation failed safely for {task.file_path}")
                    return False
                context.update(result["path"], result["content"])
                self.memory.save_file(result["path"], result["content"])
            targets = ("backend",) if stage.startswith("backend") else ("frontend",)
            print(f"Starting {targets[0]} validation after {stage}...")
            if not self._repair_stage(workspace, context, project_description, targets):
                print(f"Stage failed validation: {stage}: {self.validator.last_error}")
                return False

        final_targets = tuple(target for target in ("backend", "frontend") if getattr(blueprint, f"{target}_files"))
        return self.validator.validate(workspace.root, final_targets)
