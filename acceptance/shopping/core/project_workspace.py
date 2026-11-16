from pathlib import Path


class ProjectWorkspace:

    def __init__(self, project_name, base="output"):

        # ``base`` defaults to the historical output/ root; a caller that needs a
        # different parent (a reconstruction output directory, a test temporary
        # directory) passes it explicitly instead of post-processing the path.
        self.root = Path(base) / project_name

        self.root.mkdir(
            parents=True,
            exist_ok=True
        )


    def write_file(self, path, content):

        if not isinstance(content, str):

            import json

            content = json.dumps(
                content,
                indent=4,
                ensure_ascii=False
            )


        file_path = self.root / path

        file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


        file_path.write_text(
            content,
            encoding="utf-8"
        )


    def read_file(self, path):

        file_path = self.root / path

        if file_path.exists():
            return file_path.read_text(
                encoding="utf-8"
            )

        return ""


    def list_files(self):

        return [
            str(file.relative_to(self.root))
            for file in self.root.rglob("*")
            if file.is_file()
        ]
