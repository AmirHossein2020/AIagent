from pathlib import Path
import shutil


class TemplateGeneratorAgent:
    def __init__(self):
        self.template_root = Path("templates")

    def _copy(self, template_name, destination):
        source = self.template_root / template_name
        if not source.exists():
            raise FileNotFoundError(f"Template folder not found: {source}")
        shutil.copytree(source, destination, dirs_exist_ok=True)

    def generate(self, workspace):
        self._copy("django", workspace.root / "backend")
        print("Django template copied.")

    def generate_react(self, workspace):
        self._copy("react", workspace.root / "frontend")
        print("React template copied.")
