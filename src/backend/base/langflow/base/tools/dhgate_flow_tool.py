from typing_extensions import override
from langflow.helpers.flow import get_flow_inputs
from langflow.base.tools.flow_tool import FlowTool
from langflow.graph import Vertex
from pydantic.v1 import BaseModel, Field, create_model
from langchain_core.tools import BaseTool, ToolException
from langchain_core.runnables import RunnableConfig


# dhgate fix: 支持function calling的参数为非必需
class DhgateFlowTool(FlowTool):
    def build_schema_from_inputs(self, name: str, inputs: list[Vertex]) -> type[BaseModel]:
        fields = {}
        required = []
        for input_ in inputs:
            field_name = input_.display_name.lower().replace(" ", "_")
            description = input_.description
            fields[field_name] = (str, Field(default="", description=description))
            field_required = {key: value for key, value in input_.data["node"]["template"].items() if
                              isinstance(value, dict)}.get('input_value', {}).get('required', False)
            if field_required:
                required.append(field_name)
        return create_model(name, __config__=type('Config', (), {'schema_extra': {'required': required}}),
                            **fields)

    @override
    def get_input_schema(  # type: ignore[misc]
            self, config: RunnableConfig | None = None
    ) -> type[BaseModel]:
        """The tool's input schema."""
        if self.args_schema is not None:
            return self.args_schema
        if self.graph is not None:
            return self.build_schema_from_inputs(self.name, get_flow_inputs(self.graph))
        msg = "No input schema available."
        raise ToolException(msg)

    def create_required_model(self, base_model: BaseModel, required_fields) -> BaseModel:
        # 创建一个新类，继承自 base_model 的类
        class RequiredModel(base_model):
            @classmethod
            def schema(cls, by_alias: bool = False):
                original_schema = super().schema(by_alias)
                # 更新 schema 增加 required 属性
                original_schema['required'] = required_fields
                return original_schema

        return RequiredModel

    @property
    def tool_call_schema(self) -> type[BaseModel]:
        full_schema = self.get_input_schema()
        new_model = super().tool_call_schema
        return self.create_required_model(new_model, full_schema.schema().get('required', []))
