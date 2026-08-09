from dataclasses import dataclass


@dataclass
class Task:
    agent: str
    file_path: str
    description: str
    stage: str = "default"
