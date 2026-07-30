from pathlib import Path
import json


class FileWriterAgent:

    def write(self, workspace, path, content):

        # Convert any non-string AI output safely
        content = self._normalize_content(content)

        workspace.write_file(
            path,
            content
        )

        print(f"Created: {path}")


    def _normalize_content(self, content):

        # Already text
        if isinstance(content, str):
            return content


        # Dictionary or list (JSON files like package.json)
        if isinstance(content, (dict, list)):

            return json.dumps(
                content,
                indent=4,
                ensure_ascii=False
            )


        # Boolean, number, None, etc.
        return str(content)



    def create_project(self, blueprint):

        root = (
            Path("output") /
            blueprint.project_name.replace(" ", "_")
        )

        root.mkdir(
            parents=True,
            exist_ok=True
        )


        for folder in (
            blueprint.backend_folders +
            blueprint.frontend_folders
        ):

            (root / folder).mkdir(
                parents=True,
                exist_ok=True
            )


        return root



    def write_file(
        self,
        project_root,
        relative_path,
        content
    ):

        content = self._normalize_content(content)

        path = project_root / relative_path

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


        with open(
            path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(content)