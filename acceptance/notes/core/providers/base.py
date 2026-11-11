from abc import ABC, abstractmethod


class BaseProvider(ABC):


    name = "Base"


    @abstractmethod
    def chat(
        self,
        system_prompt,
        user_prompt
    ):
        pass