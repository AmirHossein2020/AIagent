from core.providers.groq_provider import GroqProvider
from core.providers.gemini_provider import GeminiProvider


class AIRouter:


    def __init__(self):

        self.providers = {

            "planner": [
                GeminiProvider(),
                GroqProvider(
                    model="llama-3.1-8b-instant"
                )
            ],


            "architect": [
                GeminiProvider(),
                GroqProvider(
                    model="llama-3.1-8b-instant"
                )
            ],


            "backend": [
                GroqProvider(
                    model="llama-3.1-8b-instant"
                ),
                GeminiProvider()
            ],


            "frontend": [
                GroqProvider(
                    model="llama-3.1-8b-instant"
                ),
                GeminiProvider()
            ],


            "reviewer": [
                GeminiProvider(),
                GroqProvider(
                    model="llama-3.1-8b-instant"
                )
            ],


            "fixer": [
                GroqProvider(
                    model="llama-3.1-8b-instant"
                ),
                GeminiProvider()
            ]

        }



    def chat(
        self,
        agent,
        system_prompt,
        user_prompt
    ):


        providers = self.providers.get(agent)


        if not providers:

            raise Exception(
                f"No AI provider assigned for agent: {agent}"
            )



        for provider in providers:


            try:


                print(
                    f"{agent} using {provider.name}"
                )


                result = provider.chat(
                    system_prompt,
                    user_prompt
                )


                if result:


                    print(
                        f"{provider.name} success"
                    )


                    return result



                print(
                    f"{provider.name} returned empty"
                )



            except Exception as e:


                print(
                    f"{provider.name} failed:",
                    e
                )



        raise Exception(
            f"All AI providers failed for agent: {agent}"
        )