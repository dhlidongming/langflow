from functools import partial
from typing import Union

from langchain_core.tools import create_retriever_tool
from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.field_typing import Tool, Retriever
from langflow.schema import Data
from langflow.inputs import MultilineInput, IntInput, HandleInput
from langchain_core.tools.retriever import _get_relevant_documents
from langchain_core.prompts import PromptTemplate


class RetrieverLCToolComponent(LCToolComponent):
    display_name = "RetrieverLCTool"
    description = "Tool for interacting with retriever"
    name = "RetrieverLCTool"

    inputs = [
        MultilineInput(
            name="query",
            display_name="Input",
        ),
        IntInput(name="k", display_name="Number of results", value=4, required=True),
        HandleInput(name="retriever", display_name="Retriever", input_types=["Retriever"]),
    ]

    def build_tool(self) -> Tool:
        return create_retriever_tool(
            retriever=self.retriever,
            name="retriever_tool",
            description="Receive a query and retrieve documents. ",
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
