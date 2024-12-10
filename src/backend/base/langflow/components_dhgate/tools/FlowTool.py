from typing import Any

from loguru import logger
from typing_extensions import override

from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.base.tools.flow_tool import FlowTool
from langflow.field_typing import Tool
from langflow.graph.graph.fast_graph import FastGraph
from langflow.helpers.flow import get_flow_inputs
from langflow.io import BoolInput, DropdownInput, Output, StrInput
from langflow.schema import Data
from langflow.schema.dotdict import dotdict
from langflow.graph import Vertex
from pydantic.v1 import BaseModel, Field, create_model
from langchain_core.tools import BaseTool, ToolException
from langchain_core.runnables import RunnableConfig
from langchain_core.tools.base import get_all_basemodel_annotations, _is_injected_arg_type, _create_subset_model


class FlowToolComponent(LCToolComponent):
    display_name = "将flow作为工具"
    description = "将配置好的flow作为一个工具，可以在agent中调用。"
    field_order = ["flow_name", "name", "description", "return_direct"]
    trace_type = "tool"
    name = "FlowTool"
    beta = True

    def get_flow_names(self) -> list[str]:
        flow_datas = self.list_flows()
        return [flow_data.data["name"] for flow_data in flow_datas]

    def get_flow(self, flow_name: str) -> Data | None:
        """Retrieves a flow by its name.

        Args:
            flow_name (str): The name of the flow to retrieve.

        Returns:
            Optional[Text]: The flow record if found, None otherwise.
        """
        flow_datas = self.list_flows()
        for flow_data in flow_datas:
            if flow_data.data["name"] == flow_name:
                return flow_data
        return None

    @override
    def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        if field_name == "flow_name":
            build_config["flow_name"]["options"] = self.get_flow_names()

        return build_config

    inputs = [
        DropdownInput(
            name="flow_name", display_name="flow名称", info="要运行的flow的名称。", refresh_button=True
        ),
        StrInput(
            name="tool_name",
            display_name="名称",
            info="工具的名称。",
        ),
        StrInput(
            name="tool_description",
            display_name="描述",
            info="工具的描述。",
        ),
        BoolInput(
            name="return_direct",
            display_name="直接返回",
            info="直接从工具返回结果。",
            advanced=True,
        ),
    ]

    outputs = [
        Output(name="api_build_tool", display_name="Tool（Agent）", method="build_tool"),
    ]

    def build_tool(self) -> Tool:
        FlowTool.update_forward_refs()
        if "flow_name" not in self._attributes or not self._attributes["flow_name"]:
            msg = "Flow name is required"
            raise ValueError(msg)
        flow_name = self._attributes["flow_name"]
        flow_data = self.get_flow(flow_name)
        if not flow_data:
            msg = "Flow not found."
            raise ValueError(msg)
        graph = FastGraph.from_payload(flow_data.data["data"])
        try:
            graph.set_run_id(self.graph.run_id)
        except Exception:  # noqa: BLE001
            logger.opt(exception=True).warning("Failed to set run_id")
        inputs = get_flow_inputs(graph)

        # dhgate fix: 支持function calling的参数为非必需
        class FlowToolNew(FlowTool):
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
                fields = []
                for name, type_ in get_all_basemodel_annotations(full_schema).items():
                    if not _is_injected_arg_type(type_):
                        fields.append(name)
                new_model = _create_subset_model(
                    self.name, full_schema, fields, fn_description=self.description
                )
                return self.create_required_model(new_model, full_schema.schema().get('required', []))

        tool = FlowToolNew(
            name=self.tool_name,
            description=self.tool_description,
            graph=graph,
            return_direct=self.return_direct,
            inputs=inputs,
            flow_id=str(flow_data.id),
            user_id=str(self.user_id),
        )
        description_repr = repr(tool.description).strip("'")
        args_str = "\n".join([f"- {arg_name}: {arg_data['description']}" for arg_name, arg_data in tool.args.items()])
        self.status = f"{description_repr}\nArguments:\n{args_str}"
        return tool
