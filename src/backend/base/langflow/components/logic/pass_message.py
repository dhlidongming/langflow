from langflow.custom.custom_component.component import Component
from langflow.io import MessageInput
from langflow.schema.message import Message
from langflow.template.field.base import Output


class PassMessageComponent(Component):
    display_name = "传递消息"
    description = "无修改地转发输入消息。"
    name = "Pass"
    icon = "arrow-right"
    legacy: bool = True

    inputs = [
        MessageInput(
            name="input_message",
            display_name="输入消息",
            info="要转发的消息。",
            required=True,
        ),
        MessageInput(
            name="ignored_message",
            display_name="忽略的消息",
            info="要忽略的第二条消息。用作确保连贯性的解决方案。",
            advanced=True,
        ),
    ]

    outputs = [
        Output(display_name="输出消息", name="output_message", method="pass_message"),
    ]

    def pass_message(self) -> Message:
        self.status = self.input_message
        return self.input_message
