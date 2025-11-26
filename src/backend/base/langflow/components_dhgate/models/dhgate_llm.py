import operator
from functools import reduce
import json
import warnings

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage, SystemMessage
from pydantic.v1 import SecretStr
from langflow.field_typing import LanguageModel
from langflow.base.models.model import LCModelComponent

from langflow.components.openai.openai_chat_model import OpenAIModelComponent
from langflow.schema.message import Message
from langflow.field_typing.range_spec import RangeSpec
from langflow.inputs import (
    BoolInput,
    DictInput,
    DropdownInput,
    FloatInput,
    IntInput,
    SecretStrInput,
    StrInput,
    DataInput,
    MessageTextInput,
    SliderInput
)

SUPPORT_MODEL_NAMES = [
    "dhgate-aiagent-model",
    "gpt-oss-120b-chat",
    "gpt-oss-120b",
    "deepseek-r1",
    "tars-claude-4.5-sonnet",
    "tars-claude-3-7-sonnet",
]


class DHGateLLMModelComponent(OpenAIModelComponent):
    display_name = "大模型"
    description = "基于大模型网关的大模型，生成文本"
    name = "DHGateLLMModel"

    inputs = [
        *LCModelComponent._base_inputs,
        IntInput(
            name="max_tokens",
            display_name="最大生成长度",
            advanced=True,
            info="生成的最大 token 数量。设置为 0 表示不限制 token。",
            range_spec=RangeSpec(min=0, max=128000),
        ),
        DictInput(
            name="model_kwargs",
            display_name="额外的模型参数",
            advanced=True,
            info="传递给模型的额外参数。",
        ),
        BoolInput(
            name="json_mode",
            display_name="JSON 模式",
            advanced=True,
            info="如果为True，则无论是否传递schema，它都将输出JSON。",
        ),
        DropdownInput(
            name="model_name",
            display_name="模型名称",
            advanced=False,
            options=SUPPORT_MODEL_NAMES,
            value=SUPPORT_MODEL_NAMES[0],
            combobox=True,
            real_time_refresh=True,
        ),
        StrInput(
            name="openai_api_base",
            display_name="大模型网关Base URL",
            advanced=True,
            value="https://llm.dhgateinternal.com",
        ),
        SliderInput(
            name="temperature",
            display_name="温度",
            info="控制生成文本的随机性。值越高，生成的文本越随机。",
            value=0.1,
            range_spec=RangeSpec(min=0, max=1, step=0.01),
            show=True,
        ),
        IntInput(
            name="seed",
            display_name="种子",
            info="种子控制着作业的可重复性。",
            advanced=True,
            value=1,
        ),
        IntInput(
            name="max_retries",
            display_name="最大重试次数",
            info="模型生成的最大重试次数。",
            advanced=True,
            value=5,
        ),
        IntInput(
            name="timeout",
            display_name="超时",
            info="请求大模型的超时时间",
            advanced=True,
            value=700,
        )
    ]

    inputs += [
        DataInput(
            name="chat_history",
            display_name="聊天记录",
            is_list=True,
            info="聊天记录，请从'聊天记忆'组件获取，或者手动拼接Data类型数据",
        ), MessageTextInput(
            name="assistant_prefix",
            display_name="指定大模型回答的开头",
            info="提供大模型开头的消息，来让模型补全其余的消息。只有部分模型支持本参数。"
        )
    ]

    async def text_response(self) -> Message:
        input_value = self.input_value
        chat_history = self.chat_history
        assistant_prefix = self.assistant_prefix
        if assistant_prefix:
            input_value = [
                HumanMessage(input_value.text),
                AIMessage(assistant_prefix)
            ]
        if chat_history:
            chat_history = [HumanMessage(i.text) if i.sender_name.lower() == 'user' else AIMessage(i.text) for i in
                            chat_history]
            messages = [
                *chat_history
            ]
            if isinstance(input_value, Message):
                messages.append(HumanMessage(input_value.text))
            elif isinstance(input_value, list):
                messages += input_value
            else:
                raise TypeError(f"输入格式错误:{type(input_value)}")
            input_value = messages
        if isinstance(input_value, list):
            template = ChatPromptTemplate.from_messages(input_value)
            template.messages = [i.to_json()['kwargs'] for i in template.messages]
            input_value = Message.from_lc_prompt(template)
        stream = self.stream
        system_message = self.system_message
        output = self.build_model()
        result = await self.get_chat_result(
            runnable=output, stream=stream, input_value=input_value, system_message=system_message
        )
        self.status = result
        return result

    def build_model(self) -> LanguageModel:  # type: ignore[type-var]
        # self.output_schema is a list of dictionaries
        # let's convert it to a dictionary
        api_key = self.variables('dhgate-llm-api-key', '')
        temperature = self.temperature
        model_name: str = self.model_name
        max_tokens = self.max_tokens
        model_kwargs = self.model_kwargs or {}
        api_base = self.openai_api_base
        json_mode = self.json_mode
        seed = self.seed
        max_retries = self.max_retries
        timeout = self.timeout

        output = ChatOpenAI(
            max_tokens=max_tokens or None,
            model_kwargs=model_kwargs,
            model=model_name,
            base_url=api_base,
            api_key=api_key,
            temperature=temperature if temperature is not None else 0.1,
            seed=seed,
            max_retries=max_retries,
            timeout=timeout,
        )
        if json_mode:
            output = output.bind(response_format={"type": "json_object"})

        return output  # type: ignore

    def _get_exception_message(self, e: Exception):
        """Get a message from an OpenAI exception.

        Args:
            e (Exception): The exception to get the message from.

        Returns:
            str: The message from the exception.
        """
        try:
            from openai import BadRequestError
        except ImportError:
            return None
        if isinstance(e, BadRequestError):
            message = e.body.get("message")
            if message:
                return message
        return None
