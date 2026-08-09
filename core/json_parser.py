import json


def clean_json(response: str) -> dict | list:

    response = str(response)
    response = response.replace("```json", "")
    response = response.replace("```", "")
    response = response.strip()

    object_start = response.find("{")
    array_start = response.find("[")

    if object_start == -1 and array_start == -1:
        raise ValueError("JSON not found")

    if array_start != -1 and (object_start == -1 or array_start < object_start):
        start = array_start
        end = response.rfind("]")
    else:
        start = object_start
        end = response.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError("JSON not found")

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


            if inside_string:
                if char == "\n":
                    repaired.append("\\n")
                    continue
                if char == "\r":
                    repaired.append("\\r")
                    continue
                if char == "\t":
                    repaired.append("\\t")
                    continue
                if ord(char) < 0x20:
                    continue

            repaired.append(char)


            if char == "\\" and not escape:
                escape = True
            else:
                escape = False


        fixed = "".join(repaired)


        return json.loads(fixed)