from pathlib import Path


class SearchTool:

    def search(self, folder, keyword):

        matches = []

        for file in Path(folder).rglob("*"):

            if not file.is_file():
                continue

            try:
                text = file.read_text(encoding="utf-8")

                if keyword in text:
                    matches.append(str(file))

            except Exception:
                pass

        return matches