from pathlib import Path
import json
from core.requirements import normalize_requirements


class FileWriterAgent:


    BLOCKED_PATHS = [
        "backend/backend",
        "backend/api",
        "backend/apps.py",
        "frontend/src/index.js"
    ]



    def write(
        self,
        workspace,
        path,
        content
    ):


        content = self._normalize_content(content)


        if not content.strip():

            print(
                f"Skipped empty file: {path}"
            )

            return False



        return self.write_file(
            workspace,
            path,
            content
        )



    def _normalize_content(
        self,
        content
    ):


        if isinstance(content, str):

            return content



        if isinstance(content, (dict,list)):

            return json.dumps(
                content,
                indent=4,
                ensure_ascii=False
            )



        if content is None:

            return ""



        return str(content)



    def _validate_path(
        self,
        path
    ):
        path = str(path).replace("\\", "/").strip()

        if not path or path.startswith("/") or ":" in path:
            print(f"Blocked invalid path: {path}")
            return False

        parts = path.split("/")
        if any(part in {"", ".", ".."} for part in parts):
            print(f"Blocked invalid path: {path}")
            return False

        if parts[0] not in {"backend", "frontend"}:
            print(f"Blocked invalid path: {path}")
            return False


        for blocked in self.BLOCKED_PATHS:

            if blocked in path:

                print(
                    f"Blocked invalid path: {path}"
                )

                return False


        return True



    def _fix_requirements(
        self,
        content
    ):


        return normalize_requirements(content)



    def create_project(
        self,
        blueprint
    ):


        root = (
            Path("output") /
            blueprint.project_name.replace(
                " ",
                "_"
            )
        )


        root.mkdir(
            parents=True,
            exist_ok=True
        )


        for folder in (
            blueprint.backend_folders +
            blueprint.frontend_folders
        ):


            folder_path = root / folder


            folder_path.mkdir(
                parents=True,
                exist_ok=True
            )


            print(
                f"Created folder: {folder_path}"
            )



        return root




    def write_file(
        self,
        project_root,
        relative_path,
        content
    ):


        if not self._validate_path(relative_path):

            return False



        content = self._normalize_content(
            content
        )



        if relative_path.endswith(
            "requirements.txt"
        ):
            try:
                content = self._fix_requirements(content)
            except ValueError as error:
                print(f"Blocked invalid requirements.txt: {error}")
                return False



        if hasattr(project_root,"root"):

            project_root = project_root.root



        project_root = Path(
            project_root
        )



        project_root = project_root.resolve()
        path = (project_root / relative_path).resolve()

        try:
            path.relative_to(project_root)
        except ValueError:
            print(f"Blocked path outside workspace: {relative_path}")
            return False



        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )



        if path.suffix == ".json":


            try:

                json.loads(content)


            except json.JSONDecodeError as e:


                print(
                    f"Invalid JSON blocked: {relative_path}"
                )


                print(e)


                return False




        if path.exists():

            print(
                f"Updating existing file: {path}"
            )



        with open(
            path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(content)



        print(
            f"Written: {path}"
        )


        return True
