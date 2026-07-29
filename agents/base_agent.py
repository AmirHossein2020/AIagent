from abc import ABC, abstractmethod
from core.ai_client import AIClient


class BaseAgent(ABC):

    def __init__(self):
        self.ai = AIClient()

    @abstractmethod
    def generate(self, *args, **kwargs):
        pass