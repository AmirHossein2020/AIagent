from pathlib import Path


class PromptLoader:

    @staticmethod
    def load(name):

        path = Path("prompts") / f"{name}.txt"

        return path.read_text(encoding="utf-8")