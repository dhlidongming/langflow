from typing import Any

from langchain_text_splitters import NLTKTextSplitter, TextSplitter

from langflow.base.textsplitters.model import LCTextSplitterComponent
from langflow.inputs.inputs import DataInput, IntInput, MessageTextInput
from langflow.utils.util import unescape_string


class NaturalLanguageTextSplitterComponent(LCTextSplitterComponent):
    display_name = "自然语言文本分割器"
    description = "基于自然语言边界分割文本，针对指定语言进行了优化。"
    documentation = (
        "https://python.langchain.com/v0.1/docs/modules/data_connection/document_transformers/split_by_token/#nltk"
    )
    name = "NaturalLanguageTextSplitter"
    icon = "LangChain"
    inputs = [
        IntInput(
            name="chunk_size",
            display_name="块大小",
            info="分割后每个块的最大字符数。",
            value=1000,
        ),
        IntInput(
            name="chunk_overlap",
            display_name="块重叠",
            info="连续块之间重叠的字符数。",
            value=200,
        ),
        DataInput(
            name="data_input",
            display_name="输入",
            info="需要分割的文本数据。",
            input_types=["Document", "Data"],
            required=True,
        ),
        MessageTextInput(
            name="separator",
            display_name="分隔符",
            info='分割文本时使用的分隔符字符。\n如果留空，则默认使用"\\n\\n"。',
        ),
        MessageTextInput(
            name="language",
            display_name="语言",
            info='文本的语言。默认是"英语"。支持多种语言以更好地识别文本边界。',
        ),
    ]

    def get_data_input(self) -> Any:
        return self.data_input

    def build_text_splitter(self) -> TextSplitter:
        separator = unescape_string(self.separator) if self.separator else "\n\n"
        return NLTKTextSplitter(
            language=self.language.lower() if self.language else "english",
            separator=separator,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
