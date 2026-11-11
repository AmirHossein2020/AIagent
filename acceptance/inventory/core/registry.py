from agents.backend import BackendAgent
from agents.reviewer import ReviewerAgent


class AgentRegistry:

    def __init__(self):

        self.agents = {
            "backend": BackendAgent(),
            "reviewer": ReviewerAgent(),
        }

    def get(self, name):
        return self.agents[name]