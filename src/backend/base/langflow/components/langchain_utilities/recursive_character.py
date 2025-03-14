from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter, TextSplitter

from langflow.base.textsplitters.model import LCTextSplitterComponent
from langflow.inputs.inputs import DataInput, IntInput, MessageTextInput
from langflow.utils.util import unescape_string


class RecursiveCharacterTextSplitterComponent(LCTextSplitterComponent):
    display_name: str = "递归字符分割器"
    description: str = "尝试保持所有相关文本在一起的文本分割器。"
    documentation: str = "https://docs.langflow.org/components/text-splitters#recursivecharactertextsplitter"
    name = "RecursiveCharacterTextSplitter"
    icon = "LangChain"

    inputs = [
        IntInput(
            name="chunk_size",
            display_name="块大小",
            info="每个块的最大长度。",
            value=1000,
        ),
        IntInput(
            name="chunk_overlap",
            display_name="块重叠",
            info="块与块之间的重叠量。",
            value=200,
        ),
        DataInput(
            name="data_input",
            display_name="输入",
            info="要分割的文本。",
            input_types=["Document", "Data数据"],
            required=True,
        ),
        MessageTextInput(
            name="separators",
            display_name="分隔符",
            info='要用于分割的字符。\n如果留空，默认为["\\n\\n", "\\n", " ", ""].',
            is_list=True,
        ),
    ]
    def get_data_input(self) -> Any:
        return self.data_input

    def build_text_splitter(self) -> TextSplitter:
        if not self.separators:
            separators: list[str] | None = None
        else:
            # check if the separators list has escaped characters
            # if there are escaped characters, unescape them
            separators = [unescape_string(x) for x in self.separators]

        return RecursiveCharacterTextSplitter(
            separators=separators,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
