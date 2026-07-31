from agents.manager import ManagerAgent
from agents.planner import PlannerAgent
from agents.file_writer import FileWriterAgent
from agents.architecture import ArchitectureAgent
from agents.backend_generator import BackendGeneratorAgent
from agents.django_core_generator import DjangoCoreGeneratorAgent
from agents.frontend_generator import FrontendGeneratorAgent
from agents.api_generator import APIGeneratorAgent
from agents.validator import ProjectValidatorAgent
from core.memory import ProjectMemory
from core.project_workspace import ProjectWorkspace
from core.task_queue import TaskQueue
from agents.fixer import FixerAgent
from agents.executor import ExecutionAgent

class Orchestrator:


    def __init__(self):

        self.validator = ProjectValidatorAgent()
        self.manager = ManagerAgent()

        self.planner = PlannerAgent()

        self.architecture = ArchitectureAgent()

        self.django_core = DjangoCoreGeneratorAgent()

        self.backend_generator = BackendGeneratorAgent()

        self.frontend_generator = FrontendGeneratorAgent()

        self.api_generator = APIGeneratorAgent()

        self.writer = FileWriterAgent()

        self.memory = ProjectMemory()

        self.fixer = FixerAgent()

        self.executor = ExecutionAgent()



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


        self.memory.set_project(
            plan
        )



        # ==========================
        # 4. Django Core Generation
        # ==========================

        print("\nGenerating Django Core...\n")


        core_files = self.django_core.generate(
            project_description
        )


        for filename, content in core_files.items():

            path = (
                "backend/" + filename
            )


            self.writer.write(
                workspace,
                path,
                content
            )



        # ==========================
        # 5. Backend Apps Generation
        # ==========================

        backend_apps = architecture.get(
            "backend_apps",
            []
        )


        for app in backend_apps:


            print(
                f"\nGenerating backend app: {app}"
            )


            files = self.backend_generator.generate(
                project_description,
                app
            )


            if files:

                self.writer.write(
                    workspace,
                    "backend/apps/" + app + "/" + files["path"],
                    files["content"]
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

        while not queue.empty():

            task = queue.next()

            print(
                f"[{task.agent.upper()}] {task.file_path}"
            )


            # FRONTEND TASKS
            if task.agent == "frontend":

                print(
                    f"\nGenerating frontend: {task.file_path}"
                )

                result = self.frontend_generator.generate(
                    project_description,
                    task.file_path
                )


            # BACKEND TASKS
            elif task.agent == "backend":

                print(
                    f"\nGenerating backend: {task.file_path}"
                )

                result = self.backend_generator.generate(
                    project_description,
                    task.file_path
                )


            else:

                print(
                    "Unknown agent:",
                    task.agent
                )

                continue



            # ==============================
            # SAFE RESULT HANDLING
            # ==============================

            print("\nGenerated result:")
            print(result)


            if not isinstance(result, dict):

                print(
                    "Agent did not return dictionary"
                )

                continue



            # If AI returns path/content format

            if "path" in result and "content" in result:


                self.writer.write(
                    workspace,
                    result["path"],
                    result["content"]
                )


            # If AI returns multiple files JSON

            else:


                for filename, content in result.items():

                    self.writer.write(
                        workspace,
                        filename,
                        content
                    )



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
        # 9. Validation
        # ==========================

        print(
            "\nValidating project...\n"
        )


        valid = self.validator.validate(
            workspace.root
        )


        if not valid:

            print(
                "Project has errors. Starting repair..."
            )


            error = self.validator.last_error


            print(
                "\nError sent to Fixer:\n"
            )

            print(error)


            fix = self.fixer.fix(
                error,
                project_description
            )


            if fix:


                # Code fix
                if "path" in fix and "content" in fix:


                    self.writer.write(
                        workspace,
                        fix["path"],
                        fix["content"]
                    )


                    print(
                        "Code fix applied."
                    )


                # Dependency fix
                elif "action" in fix and fix["action"] == "install":


                    import subprocess
                    import sys


                    print(
                        f"Installing {fix['package']}..."
                    )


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

                    print(
                        "Unknown fixer response."
                    )


                print(
                    "Validating again..."
                )


                valid = self.validator.validate(
                    workspace.root
                )


                if valid:

                    print(
                        "Repair successful ✅"
                    )

                else:

                    print(
                        "Repair failed ❌"
                    )


            else:

                print(
                    "Fixer failed."
                )


        else:

            print(
                "Project validation successful ✅"
            )

            print(
            "\nExecuting project tests...\n"
            )


            django_result = self.executor.run_django(
                workspace.root
            )


            react_result = self.executor.run_react(
                workspace.root
            )


            print("\nExecution Result:")
            print(django_result)
            print(react_result)