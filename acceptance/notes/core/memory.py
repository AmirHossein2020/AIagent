class ProjectMemory:

    def __init__(self):

        self.project = {}

        self.generated_files = {}

        self.decisions = {}

    def set_project(self, plan):

        self.project = plan

    def save_file(self, path, content):

        self.generated_files[path] = content

    def get_file(self, path):

        return self.generated_files.get(path)

    def remember(self, key, value):

        self.decisions[key] = value

    def recall(self, key):

        return self.decisions.get(key)