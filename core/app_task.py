from dataclasses import dataclass


@dataclass
class AppTask:
    app_name: str
    files: list[str]
    description: str