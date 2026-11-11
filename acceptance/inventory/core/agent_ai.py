from core.providers.groq_provider import GroqProvider
from core.providers.gemini_provider import GeminiProvider


class AgentAI:


    def __init__(self):

        self.models = {

            "planner":
                GeminiProvider(),

            "architect":
                GeminiProvider(),

            "backend":
                GroqProvider(),

            "frontend":
                GroqProvider(),

            "reviewer":
                GeminiProvider(),

            "fixer":
                GroqProvider()
        }



    def chat(
        self,
        agent,
        system_prompt,
        user_prompt
    ):

        provider = self.models.get(agent)


        if not provider:
            raise Exception(
                f"No AI assigned for {agent}"
            )


        print(
            f"{agent} using {provider.name}"
        )


        return provider.chat(
            system_prompt,
            user_prompt
        )