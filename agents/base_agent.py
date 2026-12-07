from abc import ABC, abstractmethod
from core.ai_client import AIClient


class BaseAgent(ABC):

    # Every child agent must define this
    name = None


    def __init__(self, ai=None):

        self.ai = ai if ai is not None else AIClient()



    def chat(
        self,
        system_prompt,
        user_prompt
    ):

        if not self.name:
            raise Exception(
                "Agent name is not defined"
            )


        return self.ai.chat(
            self.name,
            system_prompt,
            user_prompt
        )



    @abstractmethod
    def generate(self, *args, **kwargs):
        pass