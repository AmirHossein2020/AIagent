from core.providers.router import AIRouter
import json
import re


class AIClient:


    def __init__(self):

        self.router = AIRouter()



    def chat(
        self,
        system_prompt,
        user_prompt,
        agent
    ):

        return self.router.chat(
            agent,
            system_prompt,
            user_prompt
        )



    def parse_json(
        self,
        response
    ):


        if not response:

            return {}



        response = (
            response
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )



        start_object = response.find("{")
        start_array = response.find("[")



        if (
            start_object == -1
            and start_array == -1
        ):

            raise Exception(
                "No JSON found in response"
            )



        if (
            start_array != -1
            and (
                start_object == -1
                or start_array < start_object
            )
        ):

            start = start_array
            end = response.rfind("]")


        else:

            start = start_object
            end = response.rfind("}")



        json_text = response[start:end+1]



        try:

            return json.loads(
                json_text
            )


        except json.JSONDecodeError as e:


            print(
                "JSON error:",
                e
            )


            print(
                "Trying repair..."
            )


            # remove invalid control characters

            json_text = re.sub(
                r'[\x00-\x08\x0b\x0c\x0e-\x1f]',
                '',
                json_text
            )


            # fix new lines inside strings

            json_text = re.sub(
                r'(?<!\\)\n',
                r'\\n',
                json_text
            )


            try:

                return json.loads(
                    json_text
                )


            except Exception as error:

                print(
                    "JSON repair failed:",
                    error
                )

                return {}