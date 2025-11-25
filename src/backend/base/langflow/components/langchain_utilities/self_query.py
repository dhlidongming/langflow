from langchain.chains.query_constructor.base import AttributeInfo
from langchain.retrievers.self_query.base import SelfQueryRetriever

from langflow.custom.custom_component.component import Component
from langflow.inputs.inputs import HandleInput, MessageTextInput
from langflow.io import Output
from langflow.schema.data import Data
from langflow.schema.message import Message


class SelfQueryRetrieverComponent(Component):
    display_name = "Self Query检索器"
    description = "检索器，使用向量库和LLM生成向量库查询。"
    name = "SelfQueryRetriever"
    icon = "LangChain"
    legacy: bool = True

    inputs = [
        HandleInput(
            name="query",
            display_name="查询",
            info="作为输入传递的查询。",
            input_types=["Message"],
        ),
        HandleInput(
            name="vectorstore",
            display_name="向量库",
            info="作为输入传递的向量库。",
            input_types=["VectorStore"],
        ),
        HandleInput(
            name="attribute_infos",
            display_name="元数据字段信息",
            info="作为输入传递的元数据字段信息。",
            input_types=["Data"],
            is_list=True,
        ),
        MessageTextInput(
            name="document_content_description",
            display_name="文档内容描述",
            info="作为输入传递的文档内容描述。",
        ),
        HandleInput(
            name="llm",
            display_name="LLM",
            info="作为输入传递的LLM。",
            input_types=["LanguageModel"],
        ),
    ]

    outputs = [
        Output(
            display_name="检索到的文档",
            name="documents",
            method="retrieve_documents",
        ),
    ]

    def retrieve_documents(self) -> list[Data]:
        metadata_field_infos = [AttributeInfo(**value.data) for value in self.attribute_infos]
        self_query_retriever = SelfQueryRetriever.from_llm(
            llm=self.llm,
            vectorstore=self.vectorstore,
            document_contents=self.document_content_description,
            metadata_field_info=metadata_field_infos,
            enable_limit=True,
        )

        if isinstance(self.query, Message):
            input_text = self.query.text
        elif isinstance(self.query, str):
            input_text = self.query
        else:
            msg = f"Query type {type(self.query)} not supported."
            raise TypeError(msg)

        documents = self_query_retriever.invoke(input=input_text, config={"callbacks": self.get_langchain_callbacks()})
        data = [Data.from_document(document) for document in documents]
        self.status = data
        return data
