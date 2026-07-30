import subprocess


class RunnerAgent:


    def run_backend(self, root):

        subprocess.Popen(
            [
                "python",
                "manage.py",
                "runserver"
            ],
            cwd=root / "backend"
        )


    def run_frontend(self, root):

        subprocess.Popen(
            [
                "npm",
                "start"
            ],
            cwd=root / "frontend"
        )