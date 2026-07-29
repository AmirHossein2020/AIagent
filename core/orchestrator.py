from agents.manager import ManagerAgent
from agents.planner import PlannerAgent
from agents.backend import BackendAgent
from agents.file_writer import FileWriterAgent
from agents.architecture import ArchitectureAgent
from core.memory import ProjectMemory
from core.task_queue import TaskQueue


class Orchestrator:

    def __init__(self):

        self.manager = ManagerAgent()
        self.planner = PlannerAgent()

        self.backend = BackendAgent()
        self.writer = FileWriterAgent()

        self.memory = ProjectMemory()
        self.architecture = ArchitectureAgent()

    def build_project(self, project_description):

        print("\nPlanning project...\n")

        plan = self.manager.plan_project(project_description)

        architecture = self.architecture.design(project_description)
        print("\nArchitecture:\n")
        print(architecture)

        self.memory.set_project(plan)

        blueprint, tasks = self.planner.create_blueprint(plan)

        project_root = self.writer.create_project(blueprint)

        queue = TaskQueue()

        for task in tasks:
            queue.add(task)

        print(f"Total Tasks: {queue.size()}\n")

        while not queue.empty():

            task = queue.next()

            print(f"[{task.agent.upper()}] {task.file_path}")

            if task.agent == "backend":

                code = self.backend.generate(
                    project_description,
                    task.file_path,
                    self.memory
                )

                review = self.reviewer.review(
                    task.file_path,
                    code
                )

                if review.strip() != "APPROVED":
                    code = review

                self.writer.write_file(
                    project_root,
                    task.file_path,
                    code
                )

                self.memory.save_file(
                    task.file_path,
                    code
                )

            elif task.agent == "frontend":

                print("Frontend Agent is not implemented yet.\n")

        print("\nProject generation completed.")