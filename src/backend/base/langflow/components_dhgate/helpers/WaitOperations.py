# from langflow.field_typing import Data
from langflow.custom import Component
from langflow.io import MessageTextInput, Output
from langflow.schema.message import Message
from langflow.schema import Data


class WaitComponent(Component):
    display_name = "等待操作结束"
    description = "等待输入的分支全部执行完成，才继续走后面的节点"
    name = "WaitComponent"

    inputs = [
        MessageTextInput(name="input_1", display_name="Input 1", value=""),
        MessageTextInput(name="input_2", display_name="Input 2", value=""),
        MessageTextInput(name="return_text", display_name="Return", value=""),
    ]

    outputs = [
        Output(display_name="Output", name="output", method="build_output"),
    ]

    def build_output(self) -> Message:
        res = [self.input_1, self.input_2]
        self.status = self.return_text
        return Message(text=self.return_text)
