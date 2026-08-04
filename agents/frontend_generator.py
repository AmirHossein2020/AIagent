import json

from core.json_parser import clean_json
from core.ai_client import AIClient



class FrontendGeneratorAgent:

    name = "frontend"

    def __init__(self):

        self.ai = AIClient()



    def generate(
        self,
        project_description,
        file_path,
        memory=None,
        project_context=""
    ):


        system_prompt = """

You are a senior React developer.

You generate React project files.

Return ONLY valid JSON.

No markdown.
No code fences.
No explanations.


JSON FORMAT:

{
    "path": "file path",
    "content": "file content"
}


STRICT RULES:

- Escape all quotes inside content.
- Escape new lines as \\n.
- Never use raw new lines inside JSON strings.
- Never use backticks.
- Never return arrays.
- Never return objects inside content.
- Content must be a string.
- The file must be runnable React code.


"""


        user_prompt = f"""

Project:

{project_description}


Generate this file:

{file_path}


Return JSON only.

"""



        response = self.ai.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            agent="frontend"
        )


        print(
            "\n========== FRONTEND RAW ==========\n"
        )

        print(response)

        print(
            "\n==================================\n"
        )


        return self.parse_response(
            response,
            file_path
        )



    def parse_response(
        self,
        response,
        fallback_path
    ):


        if not response:

            return {
                "path": fallback_path,
                "content": ""
            }



        response = (
            response
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )


        # Extract JSON object

        start = response.find("{")
        end = response.rfind("}")


        if start == -1 or end == -1:

            return {
                "path": fallback_path,
                "content": ""
            }



        json_text = response[start:end+1]



        try:

            data = json.loads(json_text)



        except json.JSONDecodeError as e:


            print(
                "JSON ERROR:",
                e
            )


            try:

                repaired = clean_json(
                    json_text
                )

                data = json.loads(
                    repaired
                )


            except Exception as e:


                print(
                    "Repair failed:",
                    e
                )


                return {

                    "path": fallback_path,

                    "content": ""

                }




        if not isinstance(
            data,
            dict
        ):

            return {

                "path": fallback_path,

                "content": ""

            }



        # Force path

        data["path"] = fallback_path



        content = data.get(
            "content",
            ""
        )



        # Convert wrong AI outputs

        if isinstance(
            content,
            dict
        ):

            content = "\n".join(
                content.keys()
            )


        elif isinstance(
            content,
            list
        ):

            content = "\n".join(
                content
            )



        if not isinstance(
            content,
            str
        ):

            content = str(content)



        if not content.strip():

            print(
                "Empty frontend file:",
                fallback_path
            )



        return {

            "path": fallback_path,

            "content": content

        }