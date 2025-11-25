import json
import unicodedata

from langflow.custom.custom_component.component import Component
from langflow.inputs.inputs import BoolInput, MessageTextInput
from langflow.schema.message import Message
from langflow.template.field.base import Output


class JSONCleaner(Component):
    display_name = "JSON清理器"
    description = (
        "清理由LLM生成的杂乱且有时不正确的JSON字符串，"
        "以使其完全符合JSON规范。"
    )
    inputs = [
        MessageTextInput(
            name="json_str", display_name="JSON字符串", info="要清理的JSON字符串。", required=True
        ),
        BoolInput(
            name="remove_control_chars",
            display_name="移除控制字符",
            info="从JSON字符串中移除控制字符。",
            required=False,
        ),
        BoolInput(
            name="normalize_unicode",
            display_name="规范化Unicode",
            info="在JSON字符串中规范化Unicode字符。",
            required=False,
        ),
        BoolInput(
            name="validate_json",
            display_name="验证JSON",
            info="验证JSON字符串以确保其格式良好。",
            required=False,
        ),
    ]

    outputs = [
        Output(display_name="清理后的JSON字符串", name="output", method="clean_json"),
    ]

    def clean_json(self) -> Message:
        try:
            from json_repair import repair_json
        except ImportError as e:
            msg = "Could not import the json_repair package. Please install it with `pip install json_repair`."
            raise ImportError(msg) from e

        """Clean the input JSON string based on provided options and return the cleaned JSON string."""
        json_str = self.json_str
        remove_control_chars = self.remove_control_chars
        normalize_unicode = self.normalize_unicode
        validate_json = self.validate_json

        start = json_str.find("{")
        end = json_str.rfind("}")
        if start == -1 or end == -1:
            msg = "Invalid JSON string: Missing '{' or '}'"
            raise ValueError(msg)
        try:
            json_str = json_str[start : end + 1]

            if remove_control_chars:
                json_str = self._remove_control_characters(json_str)
            if normalize_unicode:
                json_str = self._normalize_unicode(json_str)
            if validate_json:
                json_str = self._validate_json(json_str)

            cleaned_json_str = repair_json(json_str)
            result = str(cleaned_json_str)

            self.status = result
            return Message(text=result)
        except Exception as e:
            msg = f"Error cleaning JSON string: {e}"
            raise ValueError(msg) from e

    def _remove_control_characters(self, s: str) -> str:
        """Remove control characters from the string."""
        return s.translate(self.translation_table)

    def _normalize_unicode(self, s: str) -> str:
        """Normalize Unicode characters in the string."""
        return unicodedata.normalize("NFC", s)

    def _validate_json(self, s: str) -> str:
        """Validate the JSON string."""
        try:
            json.loads(s)
        except json.JSONDecodeError as e:
            msg = f"Invalid JSON string: {e}"
            raise ValueError(msg) from e
        return s

    def __init__(self, *args, **kwargs):
        # Create a translation table that maps control characters to None
        super().__init__(*args, **kwargs)
        self.translation_table = str.maketrans("", "", "".join(chr(i) for i in range(32)) + chr(127))
