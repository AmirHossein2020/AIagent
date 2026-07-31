from core.blueprint import Blueprint
from core.task import Task


class PlannerAgent:


    def create_blueprint(
        self,
        plan
    ):


        blueprint = Blueprint(
            project_name=plan["project_name"]
        )


        # ================= BACKEND =================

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


            # Django config

            "backend/config/__init__.py",
            "backend/config/settings.py",
            "backend/config/urls.py",
            "backend/config/asgi.py",
            "backend/config/wsgi.py",


            # Users app

            "backend/apps/users/__init__.py",
            "backend/apps/users/apps.py",
            "backend/apps/users/models.py",
            "backend/apps/users/views.py",
            "backend/apps/users/urls.py",


            # Products app

            "backend/apps/products/__init__.py",
            "backend/apps/products/apps.py",
            "backend/apps/products/models.py",
            "backend/apps/products/views.py",
            "backend/apps/products/serializers.py",
            "backend/apps/products/urls.py",
            "backend/apps/products/admin.py",


            # Orders app

            "backend/apps/orders/__init__.py",
            "backend/apps/orders/apps.py",
            "backend/apps/orders/models.py",
            "backend/apps/orders/views.py",
            "backend/apps/orders/urls.py",


            # Cart app

            "backend/apps/cart/__init__.py",
            "backend/apps/cart/apps.py",
            "backend/apps/cart/models.py",
            "backend/apps/cart/views.py",
            "backend/apps/cart/urls.py",

        ]



        # ================= FRONTEND =================


        blueprint.frontend_folders = [

            "frontend",

            "frontend/src",

            "frontend/src/pages",

            "frontend/src/components",

            "frontend/src/services",

            "frontend/src/assets",

        ]



        blueprint.frontend_files = [

            "frontend/package.json",

            "frontend/vite.config.js",

            "frontend/index.html",


            "frontend/src/main.jsx",

            "frontend/src/App.jsx",


            "frontend/src/pages/Home.jsx",

            "frontend/src/components/Navbar.jsx",

            "frontend/src/services/api.js",

        ]



        # ================= TASKS =================


        tasks = []



        for file in blueprint.backend_files:

            tasks.append(

                Task(

                    agent="backend",

                    file_path=file,

                    description=f"Generate Django file {file}"

                )

            )



        for file in blueprint.frontend_files:

            tasks.append(

                Task(

                    agent="frontend",

                    file_path=file,

                    description=f"Generate React file {file}"

                )

            )



        return blueprint, tasks