from langflow.custom import Component
from langflow.io import BoolInput, DropdownInput, MessageInput, MessageTextInput, Output
from langflow.schema.message import Message


class ConditionComponent(Component):
    display_name = "分支判断"
    description = "根据判断条件，执行对应的输出"
    icon = "equal"
    name = "Condition"

    inputs = [
        MessageTextInput(
            name="input_text",
            display_name="Input Text",
            info="The primary text input for the operation.",
        ),
        DropdownInput(
            name="operator",
            display_name="Operator",
            options=["equals", "not equals", "contains", "starts with", "ends with"],
            info="The operator to apply for comparing the texts.",
            value="equals",
            advanced=True,
        ),
        MessageTextInput(
            name="match_text",
            display_name="Match Text",
            info="The text input to compare against.",
        ),
        BoolInput(
            name="case_sensitive",
            display_name="Case Sensitive",
            info="If true, the comparison will be case sensitive.",
            value=False,
            advanced=True,
        ),
        MessageTextInput(
            name="true_message",
            display_name="True Message",
            info="条件为True时输出文本",
        ),
        MessageTextInput(
            name="false_message",
            display_name="False Message",
            info="条件为False时输出文本",
        ),
    ]

    outputs = [
        Output(display_name="True", name="true_result", method="true_response"),
        Output(display_name="False", name="false_result", method="false_response"),
        Output(display_name="Response Message", name="response_message", method="message_response"),
    ]

    def evaluate_condition(self, input_text: str, match_text: str, operator: str, case_sensitive: bool) -> bool:
        if not case_sensitive:
            input_text = input_text.lower()
            match_text = match_text.lower()

        if operator == "equals":
            return input_text == match_text
        elif operator == "not equals":
            return input_text != match_text
        elif operator == "contains":
            return match_text in input_text
        elif operator == "starts with":
            return input_text.startswith(match_text)
        elif operator == "ends with":
            return input_text.endswith(match_text)
        return False

    def true_response(self) -> Message:
        result = self.evaluate_condition(self.input_text, self.match_text, self.operator, self.case_sensitive)
        if result:
            result = Message(text=self.true_message)
            self.status = result
            return result
        else:
            self.status = None
            self.stop("true_result")
            return None  # type: ignore

    def false_response(self) -> Message:
        result = self.evaluate_condition(self.input_text, self.match_text, self.operator, self.case_sensitive)
        if not result:
            result = Message(text=self.false_message)
            self.status = result
            return result
        else:
            self.status = None
            self.stop("false_result")
            return None  # type: ignore

    def message_response(self) -> Message:
        result = self.evaluate_condition(self.input_text, self.match_text, self.operator, self.case_sensitive)
        if result:
            result = Message(text=self.true_message)
            self.status = result
            return result
        else:
            result = Message(text=self.false_message)
            self.status = result
            return result
