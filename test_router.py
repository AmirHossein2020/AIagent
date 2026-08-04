from core.ai_client import AIClient


def main():

    ai = AIClient()

    response = ai.chat(

        system_prompt="""
You are a Python expert.
Return simple answers.
""",

        user_prompt="""
Write hello world in Python.
""",

        agent="backend"

    )

    print(response)


if __name__ == "__main__":
    main()