import json
import re


def clean_json(response):

    response = response.replace("```json", "")
    response = response.replace("```", "")

    response = response.strip()


    start = response.find("{")
    end = response.rfind("}")


    if start == -1 or end == -1:
        raise Exception("JSON not found")


    text = response[start:end+1]


    try:
        return json.loads(text)

    except json.JSONDecodeError:

        print("Trying advanced JSON repair...")


        repaired = []
        inside_string = False
        escape = False


        for char in text:

            if char == '"' and not escape:
                inside_string = not inside_string


            if char == "\n" and inside_string:
                repaired.append("\\n")

            elif char == "\r" and inside_string:
                repaired.append("\\r")

            else:
                repaired.append(char)


            if char == "\\" and not escape:
                escape = True
            else:
                escape = False


        fixed = "".join(repaired)


        return json.loads(fixed)