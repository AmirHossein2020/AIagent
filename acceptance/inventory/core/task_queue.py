from core.task import Task


class TaskQueue:

    def __init__(self):
        self.tasks: list[Task] = []

    def add(self, task: Task):
        self.tasks.append(task)

    def next(self):
        if self.tasks:
            return self.tasks.pop(0)
        return None

    def empty(self):
        return len(self.tasks) == 0

    def size(self):
        return len(self.tasks)