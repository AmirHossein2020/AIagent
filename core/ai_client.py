import json


class AIClient:
    def __init__(self, router=None):
        if router is None:
            from core.providers.router import AIRouter

            router = AIRouter()
        self.router = router

    def chat(self, system_prompt, user_prompt, agent):
        return self.router.chat(agent, system_prompt, user_prompt)

    def parse_json(self, response):
        if not response:
            return {}
        text = str(response).replace("```json", "").replace("```JSON", "").replace("```", "").strip()
        json_text = self._extract_json(text)
        if not json_text:
            print("No JSON found in response")
            return {}
        try:
            return json.loads(json_text)
        except json.JSONDecodeError as error:
            print("JSON error:", error)
        try:
            return json.loads(self._escape_controls_in_strings(json_text))
        except json.JSONDecodeError as error:
            print("JSON repair failed:", error)
            return {}

    @staticmethod
    def _extract_json(text):
        start = next((i for i, char in enumerate(text) if char in "[{"), -1)
        if start == -1:
            return ""
        opening = text[start]
        closing = "}" if opening == "{" else "]"
        depth = 0
        in_string = escaped = False
        for i in range(start, len(text)):
            char = text[i]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
            elif char == '"':
                in_string = True
            elif char == opening:
                depth += 1
            elif char == closing:
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
        return ""

    @staticmethod
    def _escape_controls_in_strings(text):
        repaired = []
        in_string = escaped = False
        for char in text:
            if in_string:
                if escaped:
                    repaired.append(char)
                    escaped = False
                elif char == "\\":
                    repaired.append(char)
                    escaped = True
                elif char == '"':
                    repaired.append(char)
                    in_string = False
                elif char == "\n":
                    repaired.append("\\n")
                elif char == "\r":
                    repaired.append("\\r")
                elif char == "\t":
                    repaired.append("\\t")
                elif ord(char) < 0x20:
                    repaired.append(f"\\u{ord(char):04x}")
                else:
                    repaired.append(char)
            else:
                repaired.append(char)
                if char == '"':
                    in_string = True
        return "".join(repaired)
