from langchain_text_splitters import CharacterTextSplitter

from langflow.custom import Component
from langflow.io import HandleInput, IntInput, MessageTextInput, Output
from langflow.schema import Data, DataFrame
from langflow.utils.util import unescape_string


class SplitTextComponent(Component):
    display_name: str = "分割文本"
    description: str = "根据指定标准将文本分割为块。"
    icon = "scissors-line-dashed"
    name = "SplitText"

    inputs = [
        HandleInput(
            name="data_inputs",
            display_name="数据输入",
            info="要拆分的数据。",
            input_types=["Data"],
            is_list=True,
            required=True,
        ),
        IntInput(
            name="chunk_overlap",
            display_name="块重叠",
            info="块之间重叠的字符数。",
            value=200,
        ),
        IntInput(
            name="chunk_size",
            display_name="块大小",
            info="每个块中的最大字符数。",
            value=1000,
        ),
        MessageTextInput(
            name="separator",
            display_name="分隔符",
            info="要拆分的字符。默认为换行。",
            value="\n",
        ),
    ]

    outputs = [
        Output(display_name="文本块", name="chunks", method="split_text"),
        Output(display_name="DataFrame", name="dataframe", method="as_dataframe"),
    ]

    def _docs_to_data(self, docs):
        return [Data(text=doc.page_content, data=doc.metadata) for doc in docs]

    def split_text(self) -> list[Data]:
        separator = unescape_string(self.separator)

        documents = [_input.to_lc_document() for _input in self.data_inputs if isinstance(_input, Data)]

        splitter = CharacterTextSplitter(
            chunk_overlap=self.chunk_overlap,
            chunk_size=self.chunk_size,
            separator=separator,
        )
        docs = splitter.split_documents(documents)
        data = self._docs_to_data(docs)
        self.status = data
        return data

    def as_dataframe(self) -> DataFrame:
        return DataFrame(self.split_text())
