from pathlib import Path


class FileTool:

    def read(self, path):
        return Path(path).read_text(encoding="utf-8")

    def write(self, path, content):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(content, encoding="utf-8")

    def exists(self, path):
        return Path(path).exists()

    def delete(self, path):
        Path(path).unlink(missing_ok=True)

    def list(self, folder):
        return list(Path(folder).rglob("*"))