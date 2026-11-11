from pathlib import Path


class Workspace:

    def __init__(self, root):

        self.root = Path(root)

    def write(self, relative_path, content):

        path = self.root / relative_path

        path.parent.mkdir(parents=True, exist_ok=True)

        path.write_text(content, encoding="utf-8")

    def read(self, relative_path):

        path = self.root / relative_path

        if not path.exists():
            return ""

        return path.read_text(encoding="utf-8")

    def exists(self, relative_path):

        return (self.root / relative_path).exists()

    def list_files(self):

        return [
            str(p.relative_to(self.root))
            for p in self.root.rglob("*")
            if p.is_file()
        ]