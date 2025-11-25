from langchain.chains import LLMMathChain

from langflow.base.chains.model import LCChainComponent
from langflow.field_typing import Message
from langflow.inputs.inputs import HandleInput, MultilineInput
from langflow.template.field.base import Output


class LLMMathChainComponent(LCChainComponent):
    display_name = "LLM数学链"
    description = "解释提示并执行Python代码以进行数学运算的链。"
    documentation = "https://python.langchain.com/docs/modules/chains/additional/llm_math"
    name = "LLMMathChain"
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

    outputs = [Output(display_name="文本", name="text", method="invoke_chain")]

    def invoke_chain(self) -> Message:
        chain = LLMMathChain.from_llm(llm=self.llm)
        response = chain.invoke(
            {chain.input_key: self.input_value},
            config={"callbacks": self.get_langchain_callbacks()},
        )
        result = response.get(chain.output_key, "")
        result = str(result)
        self.status = result
        return Message(text=result)
