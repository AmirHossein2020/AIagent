from pathlib import Path


class FileWriterAgent:

    def create_project(self, blueprint):

        root = Path("output") / blueprint.project_name.replace(" ", "_")

        root.mkdir(parents=True, exist_ok=True)

        for folder in blueprint.backend_folders + blueprint.frontend_folders:
            (root / folder).mkdir(parents=True, exist_ok=True)

        return root

    def write_file(self, project_root, relative_path, content):

        path = project_root / relative_path

        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)