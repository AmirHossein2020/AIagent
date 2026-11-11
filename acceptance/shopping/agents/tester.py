from tools.terminal import Terminal


class TesterAgent:

    def run_backend(self, project_path):

        return Terminal.run(
            "python manage.py check",
            cwd=project_path
        )