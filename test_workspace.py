from core.project_workspace import ProjectWorkspace


workspace = ProjectWorkspace(
    "TestShop"
)


workspace.write_file(
    "backend/test.py",
    "print('hello AI')"
)


print(
    workspace.list_files()
)