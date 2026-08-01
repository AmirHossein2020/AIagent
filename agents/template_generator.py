from pathlib import Path
import shutil


class TemplateGeneratorAgent:
    def __init__(self):
        self.template_root = Path("templates")

    def generate(self, workspace):
        """
        Copy Django template into the new project.
        """

        source = self.template_root / "django"
        destination = workspace.root / "backend"

        if not source.exists():
            raise FileNotFoundError(
                f"Template folder not found: {source}"
            )

        shutil.copytree(
            source,
            destination,
            dirs_exist_ok=True
        )

        print("✅ Django template copied.")