from langchain.agents import AgentExecutor, create_vectorstore_agent
from langchain.agents.agent_toolkits.vectorstore.toolkit import VectorStoreToolkit

from langflow.base.agents.agent import LCAgentComponent
from langflow.inputs import HandleInput


class VectorStoreAgentComponent(LCAgentComponent):
    display_name = "向量存储Agent"
    description = "从向量存储构建一个Agent。"
    name = "VectorStoreAgent"
    legacy = True

    inputs = [
        *LCAgentComponent._base_inputs,
        HandleInput(name="llm", display_name="语言模型", input_types=["LanguageModel"], required=True),
        HandleInput(name="vectorstore", display_name="向量存储", input_types=["VectorStoreInfo"], required=True),
    ]

    def build_agent(self) -> AgentExecutor:
        toolkit = VectorStoreToolkit(vectorstore_info=self.vectorstore, llm=self.llm)
        return create_vectorstore_agent(llm=self.llm, toolkit=toolkit, **self.get_agent_kwargs())
