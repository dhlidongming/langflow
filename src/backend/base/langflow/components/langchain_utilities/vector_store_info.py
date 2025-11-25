from langchain.agents.agent_toolkits.vectorstore.toolkit import VectorStoreInfo

from langflow.custom.custom_component.component import Component
from langflow.inputs.inputs import HandleInput, MessageTextInput, MultilineInput
from langflow.template.field.base import Output


class VectorStoreInfoComponent(Component):
    display_name = "向量存储信息"
    description = "关于向量存储的信息"
    name = "VectorStoreInfo"
    legacy: bool = True
    icon = "LangChain"

    inputs = [
        MessageTextInput(
            name="vectorstore_name",
            display_name="名称",
            info="向量存储的名称",
            required=True,
        ),
        MultilineInput(
            name="vectorstore_description",
            display_name="描述",
            info="向量存储的描述",
            required=True,
        ),
        HandleInput(
            name="input_vectorstore",
            display_name="向量存储",
            input_types=["VectorStore"],
            required=True,
        ),
    ]

    outputs = [
        Output(display_name="向量存储信息", name="info", method="build_info"),
    ]

    def build_info(self) -> VectorStoreInfo:
        self.status = {
            "name": self.vectorstore_name,
            "description": self.vectorstore_description,
        }
        return VectorStoreInfo(
            vectorstore=self.input_vectorstore,
            description=self.vectorstore_description,
            name=self.vectorstore_name,
        )
