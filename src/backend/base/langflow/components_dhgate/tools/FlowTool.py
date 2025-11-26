from typing import Any

from loguru import logger
from typing_extensions import override

from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.base.tools.flow_tool import FlowTool
from langflow.base.tools.dhgate_flow_tool import DhgateFlowTool
from langflow.field_typing import Tool
from langflow.graph.graph.fast_graph import FastGraph
from langflow.helpers.flow import get_flow_inputs
from langflow.io import BoolInput, DropdownInput, Output, StrInput
from langflow.schema import Data
from langflow.schema.dotdict import dotdict
from langflow.template.utils import update_template_values


class FlowToolComponent(LCToolComponent):
    display_name = "将flow作为工具"
    description = "将配置好的flow作为一个工具，可以在agent中调用。"
    field_order = ["flow_name", "name", "description", "return_direct"]
    trace_type = "tool"
    name = "DhgateFlowTool"
    beta = True

    async def get_flow_names(self) -> list[str]:
        flow_datas = await self.alist_flows()
        return [flow_data.data["name"] for flow_data in flow_datas]

    async def get_flow(self, flow_name: str) -> Data | None:
        """Retrieves a flow by its name.

        Args:
            flow_name (str): The name of the flow to retrieve.

        Returns:
            Optional[Text]: The flow record if found, None otherwise.
        """
        flow_datas = await self.alist_flows()
        for flow_data in flow_datas:
            if flow_data.data["name"] == flow_name:
                return flow_data
        return None

    @override
    async def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        if field_name == "flow_name":
            # 保存当前选中的值
            current_value = build_config["flow_name"].get("value")
            
            # 更新选项列表
            flow_names = await self.get_flow_names()
            build_config["flow_name"]["options"] = flow_names
            
            # 如果当前有选中的值，确保保留它
            # 即使它不在新的选项列表中，也要保留以避免丢失用户的选择
            if current_value:
                build_config["flow_name"]["value"] = current_value
                # 如果当前值不在新选项中，将其添加到选项列表中
                # 这样用户可以看到之前选中的值，即使flow可能已被删除或重命名
                if current_value not in flow_names:
                    build_config["flow_name"]["options"] = [current_value] + flow_names

        return build_config

    async def update_frontend_node(self, new_frontend_node: dict, current_frontend_node: dict):
        """保留动态字段的值和连接信息，确保更新后连线不会断开。
        
        This function is called after the code validation is done.
        It preserves the values and connections of dynamically generated fields.
        """
        frontend_node = await super().update_frontend_node(new_frontend_node, current_frontend_node)
        
        # 更新 flow_name 的 options 列表
        new_template = frontend_node.get("template", {})
        old_template = current_frontend_node.get("template", {})
        
        if "flow_name" in new_template:
            # 获取最新的 flow 列表
            flow_names = await self.get_flow_names()
            new_template["flow_name"]["options"] = flow_names
            
            # 获取旧的选中值
            old_value = old_template.get("flow_name", {}).get("value")
            
            # 如果旧值存在但不在新的 options 中，将其添加到列表开头
            # 这样即使 flow 被删除了，用户仍然可以看到之前的选择
            if old_value and old_value not in flow_names:
                new_template["flow_name"]["options"] = [old_value] + flow_names
        
        # 调用 update_template_values 保留旧字段的值和连接信息
        # 这确保了在组件更新后仍然保留其值和连线
        update_template_values(
            new_template=frontend_node["template"], 
            previous_template=current_frontend_node["template"]
        )
        
        return frontend_node

    inputs = [
        DropdownInput(
            name="flow_name",
            display_name="flow名称",
            info="要运行的flow的名称。",
            refresh_button=True,
            real_time_refresh=True,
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

    async def build_tool(self) -> Tool:
        FlowTool.update_forward_refs()
        if "flow_name" not in self._attributes or not self._attributes["flow_name"]:
            msg = "Flow name is required"
            raise ValueError(msg)
        flow_name = self._attributes["flow_name"]
        flow_data = await self.get_flow(flow_name)
        if not flow_data:
            msg = "Flow not found."
            raise ValueError(msg)
        graph = FastGraph.from_payload(flow_data.data["data"])
        try:
            graph.set_run_id(self.graph.run_id)
        except Exception:  # noqa: BLE001
            logger.opt(exception=True).warning("Failed to set run_id")
        session_id = self.graph.session_id
        graph.session_id = session_id
        graph.flow_name = flow_name
        inputs = get_flow_inputs(graph)

        tool = DhgateFlowTool(
            name=self.tool_name,
            description=self.tool_description,
            graph=graph,
            return_direct=self.return_direct,
            inputs=inputs,
            flow_id=str(flow_data.id),
            user_id=str(self.user_id),
            session_id=str(session_id)
        )
        description_repr = repr(tool.description).strip("'")
        args_str = "\n".join([f"- {arg_name}: {arg_data['description']}" for arg_name, arg_data in tool.args.items()])
        self.status = f"{description_repr}\nArguments:\n{args_str}"
        return tool
