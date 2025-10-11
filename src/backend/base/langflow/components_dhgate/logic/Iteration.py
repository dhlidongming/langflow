from typing import Any

import asyncio
from loguru import logger

from langflow.base.flow_processing.utils import build_data_from_result_data
from langflow.custom import Component
from langflow.graph.graph.base import Graph
from langflow.graph.graph.fast_graph import FastGraph
from langflow.graph.vertex.base import Vertex
from langflow.helpers.flow import get_flow_inputs
from langflow.io import DropdownInput, Output, DataInput, StrInput, BoolInput, IntInput
from langflow.schema import Data, dotdict
from langflow.template.utils import update_template_values


class IterationFlowComponent(Component):
    display_name = "循环执行flow"
    description = "选择flow，迭代执行数据"
    name = "IterationFlow"
    icon = "RefreshCcw"

    async def get_flow_names(self) -> list[str]:
        flow_data = await self.alist_flows()
        return [flow_data.data["name"] for flow_data in flow_data]

    async def get_flow(self, flow_name: str) -> Data | None:
        flow_datas = await self.alist_flows()
        for flow_data in flow_datas:
            if flow_data.data["name"] == flow_name:
                return flow_data
        return None

    async def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        if field_name == "flow_name":
            build_config["flow_name"]["options"] = await self.get_flow_names()

        for key in list(build_config.keys()):
            if key not in [x.name for x in self.inputs] + ["code", "_type", "get_final_results_only"]:
                del build_config[key]
        if field_value is not None and field_value != "" and field_name == "flow_name":
            build_config["input_data"]['info'] = f"包含字段：{list(self.get_inputs(await self.get_graph(field_value)).keys())}"

        return build_config

    async def update_frontend_node(self, new_frontend_node: dict, current_frontend_node: dict):
        """保留动态字段的值和连接信息，确保更新后连线不会断开。
        
        This function is called after the code validation is done.
        It preserves the values and connections of dynamically generated fields.
        """
        frontend_node = await super().update_frontend_node(new_frontend_node, current_frontend_node)
        
        # 调用 update_template_values 保留旧字段的值和连接信息
        # 这确保了在组件更新后仍然保留其值和连线
        update_template_values(
            new_template=frontend_node["template"], 
            previous_template=current_frontend_node["template"]
        )
        
        return frontend_node

    def get_inputs(self, graph):
        try:
            # Get all inputs from the graph
            inputs_vertex = get_flow_inputs(graph)

            filed_dict = {}
            for vertex in inputs_vertex:
                field_template = vertex.data["node"]["template"]
                for inp in field_template.keys():
                    if inp not in ["code", "_type", "files", "sender", "sender_name", "session_id",
                                   "should_store_message"]:
                        field_name = field_template[inp]["display_name"]
                        if field_name in filed_dict:
                            raise KeyError(f"flow的输入字段 {field_name} 重复，请重新命名")
                        filed_dict[field_name] = vertex.id + "|" + inp
            return filed_dict
        except Exception as e:
            logger.error(f"Error getting flow {graph.flow_name}: {str(e)}")
            raise e

    async def get_graph(self, flow_name: str) -> Graph:
        try:
            flow_data = await self.get_flow(flow_name)
            if not flow_data:
                raise ValueError(f"Flow {flow_name} not found.")
            graph = FastGraph.from_payload(flow_data.data["data"], flow_id=flow_data.data["id"], user_id=self.user_id)
            return graph
        except Exception as e:
            logger.error(f"Error getting flow {flow_name}: {str(e)}")
            raise e

    inputs = [
        DropdownInput(
            name="flow_name",
            display_name="Flow Name",
            info="The name of the flow to run.",
            options=[],
            refresh_button=True,
            real_time_refresh=True,
        ),
        DataInput(name="input_data", display_name="输入Data"),
        BoolInput(
            name="is_async",
            display_name="是否异步循环",
            value=True,
        ),
        IntInput(
            name="batch_size",
            display_name="执行任务的批次",
            value=5,
        ),
    ]

    outputs = [Output(name="outputs", display_name="Outputs", method="generate_results")]


    async def generate_results_async(self) -> list[Data]:
        flow_name = self._attributes.get("flow_name")
        graph = await self.get_graph(flow_name)
        flow_inputs = self.get_inputs(graph)
        result_data = []

        for i in range(0, len(self.input_data), self.batch_size):
            task_data = self.input_data[i: i + self.batch_size]
            tasks = []
            for d in task_data:
                data = d.data
                tweaks: dict = {}
                for display_key, flow_field_real in flow_inputs.items():
                    [node, name] = flow_field_real.split("|")
                    if node not in tweaks.keys():
                        tweaks[node] = {}
                    tweaks[node][name] = data[display_key]

                tasks.append(self.fast_run_flow(
                    tweaks=tweaks,
                    flow_name=flow_name,
                    output_type="all",
                ))

            # 批量执行任务
            all_run_outputs = await asyncio.gather(*tasks)

            # 处理每个任务的输出
            for idx, run_outputs in enumerate(all_run_outputs):
                if not run_outputs:
                    continue
                for run_output in run_outputs:
                    if run_output is not None:
                        data = self.input_data[idx].data
                        for output in run_output.outputs:
                            if output:
                                _data = build_data_from_result_data(output)
                                data['result'] = _data[0].data[_data[0].text_key] if len(_data) > 0 else None
                                result_data.append(Data(data=data))
        return result_data


    async def generate_results_sync(self) -> list[Data]:
        flow_name = self._attributes.get("flow_name")
        graph = await self.get_graph(flow_name)
        flow_inputs = self.get_inputs(graph)
        result_data = []
        for i in range(len(self.input_data)):
            data = self.input_data[i].data
            tweaks: dict = {}
            for display_key, flow_field_real in flow_inputs.items():
                [node, name] = flow_field_real.split("|")
                if node not in tweaks.keys():
                    tweaks[node] = {}
                tweaks[node][name] = data[display_key]

            try:
                run_outputs = await self.fast_run_flow(
                    # graph=graph, # graph可能没有正确build，比如每次调用执行了不同分支
                    tweaks=tweaks,
                    flow_name=flow_name,
                    output_type="all",
                )
            except Exception as e:
                raise ValueError(f"idx {i}, tweaks {tweaks}, error {str(e)},")
            if not run_outputs:
                continue
            for run_output in run_outputs:
                if run_output is not None:
                    for output in run_output.outputs:
                        if output:
                            _data = build_data_from_result_data(output)
                            data['result'] = _data[0].data[_data[0].text_key] if len(_data) > 0 else None
                            result_data.append(Data(data=data))
        return result_data

    async def generate_results(self) -> list[Data]:
        if self.is_async:
            return await self.generate_results_async()
        else:
            return await self.generate_results_sync()
