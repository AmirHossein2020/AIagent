from core import context_manager
from core.context_manager import ContextManager
from agents.manager import ManagerAgent
from agents.planner import PlannerAgent
from agents.file_writer import FileWriterAgent
from agents.architecture import ArchitectureAgent
from agents.backend_generator import BackendGeneratorAgent
from agents.template_generator import TemplateGeneratorAgent
from agents.frontend_generator import FrontendGeneratorAgent
from agents.api_generator import APIGeneratorAgent
from agents.validator import ProjectValidatorAgent
from core.memory import ProjectMemory
from core.project_workspace import ProjectWorkspace
from core.task_queue import TaskQueue
from agents.fixer import FixerAgent
from agents.executor import ExecutionAgent
from agents.reviewer import ReviewerAgent


class Orchestrator:


    def __init__(self):

        self.validator = ProjectValidatorAgent()
        self.manager = ManagerAgent()
        self.planner = PlannerAgent()
        self.architecture = ArchitectureAgent()
        self.template_generator = TemplateGeneratorAgent()
        self.backend_generator = BackendGeneratorAgent()
        self.frontend_generator = FrontendGeneratorAgent()
        self.api_generator = APIGeneratorAgent()
        self.writer = FileWriterAgent()
        self.memory = ProjectMemory()
        self.fixer = FixerAgent()
        self.executor = ExecutionAgent()
        self.reviewer = ReviewerAgent()

    def build_project(self, project_description):

        print("\nPlanning project...\n")

        # ==========================
        # 1. Project Planning
        # ==========================

        plan = self.manager.plan_project(
            project_description
        )

        # ==========================
        # 2. Architecture Design
        # ==========================

        architecture = self.architecture.design(
            project_description
        )


        print("\nArchitecture:\n")
        print(architecture)



        # ==========================
        # 3. Create Workspace
        # ==========================

        workspace = ProjectWorkspace(
            architecture["project_name"]
        )

        context_manager = ContextManager(workspace)
        context_manager.load_workspace()

        self.memory.set_project(
            plan
        )

        # ==========================
        # 4. Django Core Generation
        # ==========================

        print("\nCopying Django template...\n")

        self.template_generator.generate(
            workspace
        )

        print(
            "\nBackend generation completed."
        )

        # ==========================
        # 6. Planner Tasks
        # ==========================

        blueprint, tasks = self.planner.create_blueprint(
            plan
        )


        queue = TaskQueue()


        for task in tasks:

            queue.add(task)



        print(
            f"\nTotal Tasks: {len(tasks)}\n"
        )

        # ==========================
        # 7. Process Tasks
        # ==========================

        generators = {
            "backend": self.backend_generator,
            "frontend": self.frontend_generator,
            "api": self.api_generator,
        }

        while not queue.empty():

            task = queue.next()

            print(f"\n[{task.agent.upper()}] {task.file_path}")

            generator = generators.get(task.agent)

            if generator is None:
                print(f"Unknown agent: {task.agent}")
                continue


            project_context = context_manager.get_context(task.file_path)
            try:
                
                result = generator.generate(
                    project_description,
                    task.file_path,
                    self.memory,
                    project_context
                )

            except TypeError:
                # Older generators that don't support context yet
                result = generator.generate(
                    project_description,
                    task.file_path,
                    self.memory
                )

            if not result:
                print("Generator returned nothing.")
                continue

            if not isinstance(result, dict):
                print("Generator returned invalid data.")
                continue

            if "path" not in result or "content" not in result:
                print("Missing path/content.")
                print(result)
                continue

            review = self.reviewer.review(
                project_description,
                result["path"],
                result["content"],
                project_context
            )

            if review.get("approved"):

                self.writer.write(
                    workspace,
                    result["path"],
                    result["content"]
                )

                context_manager.update(
                    result["path"],
                    result["content"]
                )

                print("✓ Written")

                continue

            print("Reviewer rejected:")
            print(review.get("reason"))

            fixes = self.fixer.fix(
                review.get("reason"),
                project_description
            )

            if isinstance(fixes, dict):
                fixes = [fixes]

            if not fixes:
                print("Fixer failed.")
                continue

            for fix in fixes:

                if (
                    isinstance(fix, dict)
                    and "path" in fix
                    and "content" in fix
                ):

                    self.writer.write(
                        workspace,
                        fix["path"],
                        fix["content"]
                    )

                    context_manager.update(
                        fix["path"],
                        fix["content"]
                    )

                    print(f"✓ Fixed {fix['path']}")
        # ==========================
        # 8. API Integration
        # ==========================

        print(
            "\nGenerating API integration...\n"
        )


        api_files = self.api_generator.generate(
            project_description
        )


        if api_files:


            for filename, content in api_files.items():


                self.writer.write(
                    workspace,
                    "frontend/" + filename,
                    content
                )


        print(
            "\nProject generation completed."
        )
        # ==========================
        # 9. Validation + Auto Repair
        # ==========================

        print("\nValidating project...\n")

        MAX_REPAIR = 5

        for attempt in range(MAX_REPAIR):

            valid = self.validator.validate(workspace.root)

            if valid:
                print("\nProject validation successful ✅")
                break

            print(f"\nRepair attempt {attempt + 1}")

            error = self.validator.last_error

            print(error)

            fixes = self.fixer.fix(
                error,
                project_description
            )

            if not fixes:
                print("Fixer returned nothing.")
                break

            # parser returns list
            if isinstance(fixes, dict):
                fixes = [fixes]

            for fix in fixes:

                if "path" in fix and "content" in fix:

                    self.writer.write(
                        workspace,
                        fix["path"],
                        fix["content"]
                    )

                    print(f"Updated {fix['path']}")

                elif fix.get("action") == "install":

                    import subprocess
                    import sys

                    subprocess.run(
                        [
                            sys.executable,
                            "-m",
                            "pip",
                            "install",
                            fix["package"]
                        ]
                    )

        else:

            print("\nMaximum repair attempts reached.")
            return False

        if valid:
            print("\nExecuting project...\n")

            django_result = self.executor.run_django(
                workspace.root
            )

            react_result = self.executor.run_react(
                workspace.root
            )

            print(django_result)
            print(react_result)
        else:
            print("Project could not be repaired.")
            return False