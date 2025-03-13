import operator
from functools import reduce

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from pydantic.v1 import SecretStr

from langflow.components.models.openai import OpenAIModelComponent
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
        'output_schema': {'display': 'Schema',
                          'info': '模型输出的 Schema。在提示中传递关键词 JSON。如果留空，JSON 模式将被禁用。'},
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

    def text_response(self) -> Message:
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
        result = self.get_chat_result(
            runnable=output, stream=stream, input_value=input_value, system_message=system_message
        )
        self.status = result
        return result

    def build_model(self) -> LanguageModel:  # type: ignore[type-var]
        # self.output_schema is a list of dictionaries
        # let's convert it to a dictionary
        output_schema_dict: dict[str, str] = reduce(operator.ior, self.output_schema or {}, {})
        api_key = self.variables('dhgate-llm-api-key', '')
        temperature = self.temperature
        model_name: str = self.model_name
        max_tokens = self.max_tokens
        model_kwargs = self.model_kwargs or {}
        api_base = self.api_base
        json_mode = bool(output_schema_dict) or self.json_mode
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
            if output_schema_dict:
                output = output.with_structured_output(schema=output_schema_dict, method="json_mode")  # type: ignore
            else:
                output = output.bind(response_format={"type": "json_object"})  # type: ignore

        return output  # type: ignore
