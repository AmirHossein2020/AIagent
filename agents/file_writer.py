from pathlib import Path
import json
import os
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

    @staticmethod
    def _workspace_root(project_root):
        """A workspace object or a plain path, never `Path.root`.

        `hasattr(path, "root")` is true for every pathlib.Path (it is the drive
        anchor), which used to collapse the workspace to `C:\\`.
        """
        if isinstance(project_root, (str, bytes, os.PathLike)):
            return Path(project_root)
        root = getattr(project_root, "root", None)
        if root is None:
            raise TypeError("workspace must be a path or an object exposing .root")
        return Path(root)

    def _relative_path_is_safe(self, path):
        path = str(path).replace("\\", "/").strip()

        # Absolute POSIX paths, drive-rooted paths (C:/backend), UNC paths
        # (//server/share) and any other scheme all contain one of these.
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
                print(f"Blocked invalid path: {path}")
                return False

        return True

    def _validate_path(
        self,
        path
    ):
        return self._relative_path_is_safe(path)

    def _safe_target(self, project_root, relative_path):
        """Resolve the target and prove it stays inside the workspace."""
        if not self._relative_path_is_safe(relative_path):
            return None
        try:
            base = self._workspace_root(project_root).resolve()
        except (TypeError, OSError) as error:
            print(f"Blocked invalid workspace: {error}")
            return None
        target = (base / str(relative_path).replace("\\", "/")).resolve()
        try:
            target.relative_to(base)
        except ValueError:
            # Absolute escapes and symlinks that leave the workspace land here.
            print(f"Blocked path outside workspace: {relative_path}")
            return None
        return target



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



        path = self._safe_target(project_root, relative_path)
        if path is None:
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
