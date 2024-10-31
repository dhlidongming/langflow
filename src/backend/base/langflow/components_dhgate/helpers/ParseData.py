from langflow.custom import Component
from langflow.helpers.data import data_to_text
from langflow.io import DataInput, MultilineInput, Output, StrInput
from langflow.schema.message import Message


class ParseDataComponent(Component):
    display_name = "解析Data数据"
    description = "根据指定模板将Data数据转换为纯文本。"
    icon = "braces"
    name = "ParseData"

    inputs = [
        DataInput(name="data", display_name="输入Data", info="要转换为文本的数据。"),
        MultilineInput(
            name="template",
            display_name="模板",
            info="用于格式化数据的模板。它可以包含 {text}, {data} 或数据中的任何其他键。",
            value="{text}",
        ),
        StrInput(name="sep", display_name="分隔符", advanced=True, value="\n"),
    ]

    outputs = [
        Output(display_name="输出文本", name="text", method="parse_data"),
    ]

    def parse_data(self) -> Message:
        data = self.data if isinstance(self.data, list) else [self.data]
        template = self.template

        result_string = data_to_text(template, data, sep=self.sep)
        self.status = result_string
        return Message(text=result_string)
