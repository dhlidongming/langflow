from langchain.agents import create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate

from langflow.base.agents.agent import LCToolsAgentComponent
from langflow.custom.custom_component.component import _get_component_toolkit
from langflow.field_typing import Tool
from langflow.inputs import MessageTextInput
from langflow.inputs.inputs import DataInput, HandleInput
from langflow.schema import Data


class ToolCallingAgentComponent(LCToolsAgentComponent):
    display_name: str = "工具调用智能体"
    description: str = "一个设计用于在工作流中无缝利用各种工具的智能体。"
    icon = "LangChain"
    name = "ToolCallingAgent"

    inputs = [
        *LCToolsAgentComponent._base_inputs,
        HandleInput(
            name="llm",
            display_name="语言模型",
            input_types=["LanguageModel"],
            required=True,
            info="智能体用于有效执行任务的语言模型。",
        ),
        MessageTextInput(
            name="system_prompt",
            display_name="系统提示",
            info="指导智能体行为的系统提示。",
            value="You are a helpful assistant that can use tools to answer questions and perform tasks.",
        ),
        DataInput(
            name="chat_history",
            display_name="聊天记忆",
            is_list=True,
            advanced=True,
            info="此输入存储聊天历史，使智能体能够记住以前的对话。",
        ),
    ]

    def get_chat_history_data(self) -> list[Data] | None:
        return self.chat_history

    def create_agent_runnable(self):
        messages = [
            ("system", "{system_prompt}"),
            ("placeholder", "{chat_history}"),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ]
        prompt = ChatPromptTemplate.from_messages(messages)
        self.validate_tool_names()
        try:
            return create_tool_calling_agent(self.llm, self.tools or [], prompt)
        except NotImplementedError as e:
            message = f"{self.display_name} does not support tool calling. Please try using a compatible model."
            raise NotImplementedError(message) from e

    async def to_toolkit(self) -> list[Tool]:
        component_toolkit = _get_component_toolkit()
        toolkit = component_toolkit(component=self)
        tools = toolkit.get_tools(callbacks=self.get_langchain_callbacks())
        if hasattr(self, "tools_metadata"):
            tools = toolkit.update_tools_metadata(tools=tools)
        return tools
