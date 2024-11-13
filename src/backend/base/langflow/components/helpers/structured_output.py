from typing import cast

from pydantic import BaseModel, Field, create_model

from langflow.base.models.chat_result import get_chat_result
from langflow.custom import Component
from langflow.field_typing.constants import LanguageModel
from langflow.helpers.base_model import build_model_from_schema
from langflow.io import BoolInput, HandleInput, MessageTextInput, Output, StrInput, TableInput
from langflow.schema.data import Data


class StructuredOutputComponent(Component):
    display_name = "结构化输出"
    description = (
        "将LLM响应转换为**结构化数据格式**。最适合提取特定信息或创建一致的输出。"
    )
    icon = "braces"

    inputs = [
        HandleInput(
            name="llm",
            display_name="语言模型",
            info="用于生成结构化输出的语言模型。",
            input_types=["LanguageModel"],
        ),
        MessageTextInput(name="input_value", display_name="输入消息"),
        StrInput(
            name="schema_name",
            display_name="模式名称",
            info="提供输出数据模式的名称。",
        ),
        TableInput(
            name="output_schema",
            display_name="输出模式",
            info="定义模型输出的结构和数据类型。",
            table_schema=[
                {
                    "name": "name",
                    "display_name": "名称",
                    "type": "str",
                    "description": "指定输出字段的名称。",
                },
                {
                    "name": "description",
                    "display_name": "描述",
                    "type": "str",
                    "description": "描述输出字段的用途。",
                },
                {
                    "name": "type",
                    "display_name": "类型",
                    "type": "str",
                    "description": (
                        "指示输出字段的数据类型 " "(例如，str, int, float, bool, list, dict)。"
                    ),
                    "default": "text",
                },
                {
                    "name": "multiple",
                    "display_name": "多项",
                    "type": "boolean",
                    "description": "如果此输出字段应为指定类型的列表，请设置为True。",
                    "default": "False",
                },
            ],
        ),
        BoolInput(
            name="multiple",
            display_name="生成多项",
            info="如果模型应生成输出列表而不是单个输出，请设置为True。",
        ),
    ]

    outputs = [
        Output(name="structured_output", display_name="结构化输出", method="build_structured_output"),
    ]

    def build_structured_output(self) -> Data:
        if not hasattr(self.llm, "with_structured_output"):
            msg = "Language model does not support structured output."
            raise TypeError(msg)
        if not self.output_schema:
            msg = "Output schema cannot be empty"
            raise ValueError(msg)

        _output_model = build_model_from_schema(self.output_schema)
        if self.multiple:
            output_model = create_model(
                self.schema_name,
                objects=(list[_output_model], Field(description=f"A list of {self.schema_name}.")),  # type: ignore[valid-type]
            )
        else:
            output_model = _output_model
        try:
            llm_with_structured_output = cast(LanguageModel, self.llm).with_structured_output(schema=output_model)  # type: ignore[valid-type, attr-defined]

        except NotImplementedError as exc:
            msg = f"{self.llm.__class__.__name__} does not support structured output."
            raise TypeError(msg) from exc
        config_dict = {
            "run_name": self.display_name,
            "project_name": self.get_project_name(),
            "callbacks": self.get_langchain_callbacks(),
        }
        output = get_chat_result(runnable=llm_with_structured_output, input_value=self.input_value, config=config_dict)
        if isinstance(output, BaseModel):
            output_dict = output.model_dump()
        else:
            msg = f"Output should be a Pydantic BaseModel, got {type(output)} ({output})"
            raise TypeError(msg)
        return Data(data=output_dict)
