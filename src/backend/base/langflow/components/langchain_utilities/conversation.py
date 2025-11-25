from langchain.chains import ConversationChain

from langflow.base.chains.model import LCChainComponent
from langflow.field_typing import Message
from langflow.inputs.inputs import HandleInput, MultilineInput


class ConversationChainComponent(LCChainComponent):
    display_name = "对话链"
    description = "用于进行对话并从内存加载上下文的链。"
    name = "ConversationChain"
    legacy: bool = True
    icon = "LangChain"

    inputs = [
        MultilineInput(
            name="input_value", display_name="输入", info="传递给链的输入值。", required=True
        ),
        HandleInput(name="llm", display_name="语言模型", input_types=["LanguageModel"], required=True),
        HandleInput(
            name="memory",
            display_name="内存",
            input_types=["BaseChatMemory"],
        ),
    ]

    def invoke_chain(self) -> Message:
        if not self.memory:
            chain = ConversationChain(llm=self.llm)
        else:
            chain = ConversationChain(llm=self.llm, memory=self.memory)

        result = chain.invoke(
            {"input": self.input_value},
            config={"callbacks": self.get_langchain_callbacks()},
        )
        if isinstance(result, dict):
            result = result.get(chain.output_key, "")

        elif not isinstance(result, str):
            result = result.get("response")
        result = str(result)
        self.status = result
        return Message(text=result)
