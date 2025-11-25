from langchain.chains import LLMCheckerChain

from langflow.base.chains.model import LCChainComponent
from langflow.field_typing import Message
from langflow.inputs.inputs import HandleInput, MultilineInput


class LLMCheckerChainComponent(LCChainComponent):
    display_name = "LLM检查链"
    description = "具有自我验证功能的问答链。"
    documentation = "https://python.langchain.com/docs/modules/chains/additional/llm_checker"
    name = "LLMCheckerChain"
    legacy: bool = True
    icon = "LangChain"
    inputs = [
        MultilineInput(
            name="input_value",
            display_name="输入",
            info="传递给链的输入值。",
            required=True,
        ),
        HandleInput(
            name="llm",
            display_name="语言模型",
            input_types=["LanguageModel"],
            required=True,
        ),
    ]

    def invoke_chain(self) -> Message:
        chain = LLMCheckerChain.from_llm(llm=self.llm)
        response = chain.invoke(
            {chain.input_key: self.input_value},
            config={"callbacks": self.get_langchain_callbacks()},
        )
        result = response.get(chain.output_key, "")
        result = str(result)
        self.status = result
        return Message(text=result)
