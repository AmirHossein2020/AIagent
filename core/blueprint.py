from dataclasses import dataclass, field


@dataclass
class Blueprint:

    project_name: str

    backend_folders: list[str] = field(default_factory=list)

    frontend_folders: list[str] = field(default_factory=list)

    backend_files: list[str] = field(default_factory=list)

    frontend_files: list[str] = field(default_factory=list)