import os
import subprocess


class ProjectValidatorAgent:


    def validate(self, project_root):

        print("\n========== VALIDATION ==========\n")


        errors = []


        backend = project_root / "backend"


        if backend.exists():

            print("Checking Django...")


            result = subprocess.run(
                [
                    "python",
                    "manage.py",
                    "check"
                ],
                cwd=backend,
                capture_output=True,
                text=True
            )


            if result.returncode != 0:

                errors.append(
                    result.stderr
                )


        frontend = project_root / "frontend"


        if frontend.exists():

            print("Checking React...")


            if not (frontend / "package.json").exists():

                errors.append(
                    "Missing package.json"
                )


        if errors:

            print("Validation failed")

            for error in errors:
                print(error)


            return False



        print("Project valid ✅")

        return True