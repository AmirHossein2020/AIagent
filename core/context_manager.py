from pathlib import Path


class ContextManager:
    def __init__(self, workspace):
        self.workspace = workspace
        self.files = {}

    def update(self, path, content):
        """
        Save generated file in memory.
        """
        self.files[path] = content

    def get_context(self, current_file):
        """
        Returns all generated files except the current one.
        """
        context = []

        for path, content in self.files.items():
            if path != current_file:
                context.append(
                    f"### FILE: {path}\n{content}"
                )

        return "\n\n".join(context)

    def load_workspace(self):
        """
        Load existing workspace files.
        """
        root = self.workspace.root

        for file in root.rglob("*"):
            if file.is_file():
                try:
                    rel = file.relative_to(root).as_posix()
                    self.files[rel] = file.read_text(
                        encoding="utf-8",
                        errors="ignore"
                    )
                except Exception:
                    pass