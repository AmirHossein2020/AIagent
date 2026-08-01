from pathlib import Path


class ContextManager:

    def __init__(self, workspace):
        self.workspace = workspace

    def get_context(self, target_file):

        context = []

        backend = self.workspace.root / "backend"

        if not backend.exists():
            return ""

        for file in backend.rglob("*.py"):

            # don't include the file being generated
            if str(file).endswith(target_file):
                continue

            try:
                text = file.read_text(encoding="utf-8")

                context.append(
                    f"""
FILE:
{file.relative_to(backend)}

{text}
"""
                )

            except Exception:
                pass

        return "\n".join(context)