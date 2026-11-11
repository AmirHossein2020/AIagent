import subprocess
import sys


class ExecutionAgent:


    def run_command(self, command, cwd):

        print(
            f"\nRunning: {command}"
        )


        result = subprocess.run(
            command,
            cwd=cwd,
            shell=True,
            capture_output=True,
            text=True
        )


        if result.returncode != 0:

            return {
                "success": False,
                "error": result.stderr
            }


        return {
            "success": True,
            "output": result.stdout
        }



    def run_django(self, project_root):

        backend = project_root / "backend"


        steps = [

            "python manage.py migrate",

            "python manage.py test"

        ]


        results = []


        for step in steps:

            result = self.run_command(
                step,
                backend
            )

            results.append(result)


            if not result["success"]:

                break


        return results



    def run_react(self, project_root):

        frontend = project_root / "frontend"


        return self.run_command(
            "npm run build",
            frontend
        )