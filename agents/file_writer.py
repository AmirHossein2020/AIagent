from pathlib import Path
import json


class FileWriterAgent:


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

        # String content
        if isinstance(content, str):

            return content


        # JSON objects (package.json etc.)
        if isinstance(content, (dict, list)):

            return json.dumps(
                content,
                indent=4,
                ensure_ascii=False
            )


        if content is None:

            return ""


        return str(content)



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


        content = self._normalize_content(
            content
        )


        if not content.strip():

            print(
                f"Blocked empty file: {relative_path}"
            )

            return False



        # Support ProjectWorkspace object

        if hasattr(project_root, "root"):

            project_root = project_root.root



        project_root = Path(project_root)



        path = (
            project_root /
            relative_path
        )


        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )



        # Validate JSON files

        if path.suffix == ".json":

            try:

                json.loads(content)


            except json.JSONDecodeError as e:

                print(
                    f"Invalid JSON blocked: {relative_path}"
                )

                print(e)

                return False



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