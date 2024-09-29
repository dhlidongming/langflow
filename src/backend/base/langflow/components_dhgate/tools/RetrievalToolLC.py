from functools import partial
from typing import Union

from langchain_core.tools import create_retriever_tool
from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.field_typing import Tool, Retriever
from langflow.schema import Data
from langflow.inputs import MultilineInput, IntInput, HandleInput
from langflow.io import Output
from langchain_core.tools.retriever import _get_relevant_documents
from langchain_core.prompts import PromptTemplate


class RetrieverLCToolComponent(LCToolComponent):
    display_name = "向量库检索工具"
    description = "与向量库（检索器）交互的工具"
    name = "RetrieverLCTool"

    inputs = [
        MultilineInput(
            name="query",
            display_name="检索内容",
        ),
        MultilineInput(
            name="name",
            display_name="工具名称",
            value="retriever_tool",
        ),
        MultilineInput(
            name="description",
            display_name="工具描述",
            value="Receive a query and retrieve documents. ",
        ),
        IntInput(name="k", display_name="返回结果数", value=4, required=True),
        HandleInput(name="retriever", display_name="连接的检索器", input_types=["Retriever"]),
    ]

    outputs = [
        Output(name="run_model", display_name="Data（调试）", method="run_model"),
        Output(name="build_tool", display_name="Tool（Agent）", method="build_tool"),
    ]

    def build_tool(self) -> Tool:
        return create_retriever_tool(
            retriever=self.retriever,
            name=self.name,
            description=self.description,
        )

    def run_model(self) -> Union[Data, list[Data]]:
        retrieval_func = partial(
            _get_relevant_documents,
            retriever=self.retriever,
            document_prompt=PromptTemplate.from_template("{page_content}"),
            document_separator="\n\n",
        )
        results = retrieval_func(self.query)
        data = Data(text=results)
        self.status = data
        return data
