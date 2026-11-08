from pathlib import Path


class ContextManager:
    # Keep requests comfortably below provider context / TPM limits. The most
    # recently generated files are the ones a follow-up file normally needs.
    MAX_CONTEXT_CHARS = 4_000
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

        for path, content in reversed(list(self.files.items())):
            if path != current_file:
                entry = f"### FILE: {path}\n{content}"
                if sum(len(item) for item in context) + len(entry) > self.MAX_CONTEXT_CHARS:
                    break
                context.append(entry)

        return "\n\n".join(reversed(context))

    def refresh(self):
        """Re-read the workspace after a rollback or external write."""
        self.files.clear()
        self.load_workspace()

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
