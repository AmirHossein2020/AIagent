import subprocess
import sys


class ProjectValidatorAgent:


    def __init__(self):

        self.last_error = None



    def check_requirements(self, requirements_file):

        """
        Validate requirements.txt format
        """

        if not requirements_file.exists():

            self.last_error = "requirements.txt missing"

            return False


        print(
            "Checking requirements.txt..."
        )


        invalid_lines = []


        with open(
            requirements_file,
            "r",
            encoding="utf-8"
        ) as file:

            lines = file.readlines()


        for line in lines:

            line = line.strip()


            if not line:
                continue


            # valid examples:
            # Django==5.1.7
            # djangorestframework==3.15.2

            if (
                "==" not in line
                and
                ">=" not in line
                and
                "<=" not in line
            ):

                invalid_lines.append(line)



        if invalid_lines:

            self.last_error = (
                "Invalid requirements:\n"
                +
                "\n".join(invalid_lines)
            )

            print(
                self.last_error
            )

            return False



        return True




    def validate(self, project_root):

        print(
            "\n========== VALIDATION ==========\n"
        )


        errors = []



        backend = project_root / "backend"



        # ==========================
        # Backend
        # ==========================

        if backend.exists():


            requirements = backend / "requirements.txt"


            if not self.check_requirements(requirements):

                errors.append(
                    self.last_error
                )



            if requirements.exists():


                print(
                    "Installing backend dependencies..."
                )


                install = subprocess.run(

                    [
                        sys.executable,
                        "-m",
                        "pip",
                        "install",
                        "-r",
                        "requirements.txt"
                    ],

                    cwd=backend,

                    capture_output=True,

                    text=True
                )



                if install.returncode != 0:

                    errors.append(
                        install.stderr
                    )



            print(
                "Checking Django..."
            )


            result = subprocess.run(

                [
                    sys.executable,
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
                    or result.stdout
                )



        else:

            errors.append(
                "Backend folder missing"
            )




        # ==========================
        # Frontend
        # ==========================


        frontend = project_root / "frontend"



        if frontend.exists():


            print(
                "Checking React..."
            )


            if not (
                frontend / "package.json"
            ).exists():

                errors.append(
                    "Missing package.json"
                )


        else:

            errors.append(
                "Frontend folder missing"
            )




        # ==========================
        # Result
        # ==========================


        if errors:


            self.last_error = "\n".join(
                errors
            )


            print(
                "Validation failed"
            )


            print(
                self.last_error
            )


            return False



        self.last_error = None


        print(
            "Project valid ✅"
        )


        return True