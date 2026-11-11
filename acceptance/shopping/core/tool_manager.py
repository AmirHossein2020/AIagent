from tools.file_tool import FileTool
from tools.shell_tool import ShellTool
from tools.search_tool import SearchTool


class ToolManager:

    def __init__(self):
        self.file = FileTool()
        self.shell = ShellTool()
        self.search = SearchTool()