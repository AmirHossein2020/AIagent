from core.blueprint import Blueprint
from core.task import Task


class PlannerAgent:

    def create_blueprint(self, plan):

        blueprint = Blueprint(
            project_name=plan["project_name"]
        )

        # ---------------- Backend ----------------

        blueprint.backend_folders = [
            "backend",
            "backend/config",
            "backend/apps",
            "backend/apps/users",
            "backend/apps/products",
            "backend/apps/orders",
            "backend/apps/cart",
        ]

        blueprint.backend_files = [
            "backend/manage.py",
            "backend/requirements.txt",
            "backend/config/settings.py",
            "backend/config/urls.py",
            "backend/apps/products/models.py",
            "backend/apps/products/views.py",
            "backend/apps/products/serializers.py",
            "backend/apps/products/urls.py",
        ]

        # ---------------- Frontend ----------------

        blueprint.frontend_folders = [
            "frontend",
            "frontend/src",
            "frontend/src/pages",
            "frontend/src/components",
            "frontend/src/services",
        ]

        blueprint.frontend_files = [
            "frontend/package.json",
            "frontend/src/App.jsx",
            "frontend/src/main.jsx",
            "frontend/src/pages/Home.jsx",
        ]

        # ---------------- Tasks ----------------

        tasks = []

        for file in blueprint.backend_files:
            tasks.append(
                Task(
                    agent="backend",
                    file_path=file,
                    description=f"Generate {file}"
                )
            )

        for file in blueprint.frontend_files:
            tasks.append(
                Task(
                    agent="frontend",
                    file_path=file,
                    description=f"Generate {file}"
                )
            )

        return blueprint, tasks