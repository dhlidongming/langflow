import operator
from functools import reduce
import json
import warnings

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage, SystemMessage
from pydantic.v1 import SecretStr
from langflow.field_typing import LanguageModel

from langflow.components.models.openai_chat_model import OpenAIModelComponent
from langflow.schema.message import Message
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
)


class DHGateLLMModelComponent(OpenAIModelComponent):
    display_name = "大模型"
    description = "基于大模型网关的大模型，生成文本"
    name = "DHGateLLMModel"

    name_display_info = {
        'input_value': {'display': '输入文本'},
        'system_message': {'display': 'system提示词', 'info': '系统提示词，用于设置角色、背景等信息'},
        'stream': {'display': '流式输出',
                   'info': '将响应从模型中进行流式传输。流式传输仅在聊天中有效。'},
        'text_output': {'display': '文本'},
        'model_output': {'display': '语言模型'},
        'model_kwargs': {'display_name': "额外的模型参数"},
        'max_tokens': {'display': '最大生成长度',
                       'info': '生成的最大 token 数量。设置为 0 表示不限制 token。'},
        'json_mode': {'display': 'JSON 模式', 'info': '如果为True，则无论是否传递schema，它都将输出JSON。'},
        'temperature': {'display': '温度', 'info': '控制生成文本的随机性。值越高，生成的文本越随机。'},
        'seed': {'display': '种子', 'info': '种子控制着作业的可重复性。'}
    }

    inputs = []
    for _input in OpenAIModelComponent.inputs:
        if _input.name in ['openai_api_base', 'api_key']:
            continue
        if _input.name in name_display_info:
            display_info = name_display_info[_input.name]
            if 'display' in display_info:
                _input.display_name = display_info['display']
            if 'info' in display_info:
                _input.info = display_info['info']
        inputs.append(_input)

    SUPPORT_MODEL_NAMES = [
        "dhgate-aiagent-model",
        "deepseek-r1",
        "deepseek-r1-no-think",
        "tars-claude-3-7-sonnet",
    ]

    inputs += [DropdownInput(
            name="model_name",
            display_name="模型名称",
            options=SUPPORT_MODEL_NAMES,
            value=SUPPORT_MODEL_NAMES[0],
        ), StrInput(
            name="api_base",
            display_name="大模型网关Base URL",
            advanced=True,
            value="https://llm.dhgateinternal.com"
        ), DataInput(
            name="chat_history",
            display_name="聊天记录",
            is_list=True,
            info="聊天记录，请从'聊天记忆'组件获取，或者手动拼接Data类型数据",
        ), MessageTextInput(
            name="assistant_prefix",
            display_name="指定大模型回答的开头",
            info="提供大模型开头的消息，来让模型补全其余的消息。只有部分模型支持本参数。"
        )]

    async def get_chat_result(
        self,
        *,
        runnable: LanguageModel,
        stream: bool,
        input_value: str | Message,
        system_message: str | None = None,
    ):
        messages: list[BaseMessage] = []
        if not input_value and not system_message:
            msg = "The message you want to send to the model is empty."
            raise ValueError(msg)
        system_message_added = False
        if input_value:
            if isinstance(input_value, Message):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    if "prompt" in input_value:
                        prompt = input_value.load_lc_prompt()
                        if system_message:
                            prompt.messages = [
                                SystemMessage(content=system_message),
                                *prompt.messages,  # type: ignore[has-type]
                            ]
                            system_message_added = True
                        runnable = prompt | runnable
                    else:
                        messages.append(input_value.to_lc_message())
            else:
                messages.append(HumanMessage(content=input_value))

        if system_message and not system_message_added:
            messages.insert(0, SystemMessage(content=system_message))
        inputs: list | dict = messages or {}
        try:
            # TODO: Depreciated Feature to be removed in upcoming release
            if hasattr(self, "output_parser") and self.output_parser is not None:
                runnable |= self.output_parser

            runnable = runnable.with_config(
                {
                    "run_name": self.display_name,
                    "project_name": self.get_project_name(),
                    "callbacks": self.get_langchain_callbacks(),
                }
            )
            if stream:
                return runnable.astream(inputs)
            message = await runnable.ainvoke(inputs)
            result = message.content if hasattr(message, "content") else message
            if isinstance(message, AIMessage):
                status_message = self.build_status_message(message)
                self.status = status_message
            elif isinstance(result, dict):
                result = json.dumps(message, indent=4)
                self.status = result
            else:
                self.status = result
        except Exception as e:
            if message := self._get_exception_message(e):
                raise ValueError(message) from e
            raise

        return result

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
        api_base = self.api_base
        json_mode = self.json_mode
        seed = self.seed

        output = ChatOpenAI(
            max_tokens=max_tokens or None,
            model_kwargs=model_kwargs,
            model=model_name,
            base_url=api_base,
            api_key=api_key,
            temperature=temperature if temperature is not None else 0.1,
            seed=seed,
        )
        if json_mode:
            output = output.bind(response_format={"type": "json_object"})

        return output  # type: ignore
