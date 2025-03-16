from uuid import UUID

from langflow.custom import Component
from langflow.events.event_manager import EventManager
from langflow.graph import Vertex, InterfaceVertex, StateVertex, CustomComponentVertex
from loguru import logger

from langflow.graph.vertex.vertex_types import ComponentVertex
from langflow.interface import initialize


class FastVertex(Vertex):
    # TODO 可以考虑重写get_result函数，后台记录日志，不影响结果返回。
    async def _build_results(
        self, custom_component, custom_params, base_type: str, *, fallback_to_env_vars=False
    ) -> None:
        # dhgate fix: 取消节点的tracing service
        custom_component._tracing_service = None
        # dhgate fix: 避免节点的custom_repr函数执行
        custom_component.custom_repr = lambda *args: ""

        return await super()._build_results(
            custom_component=custom_component,
            custom_params=custom_params,
            fallback_to_env_vars=fallback_to_env_vars,
            base_type=self.base_type,
        )

    async def _log_transaction_async(
            self, flow_id: str | UUID, source: Vertex, status, target: Vertex | None = None, error=None
    ) -> None:
        # if self.log_transaction_tasks:
        #     # Safely await and remove completed tasks
        #     task = self.log_transaction_tasks.pop()
        #     await task
        #
        #     # Create and track new task
        # task = asyncio.create_task(log_transaction(flow_id, source, status, target, error))
        # self.log_transaction_tasks.add(task)
        # task.add_done_callback(self.log_transaction_tasks.discard)
        return


class FastInterfaceVertex(FastVertex, InterfaceVertex):
    ...


class FastStateVertex(FastVertex, StateVertex):
    ...


class FastCustomComponentVertex(FastVertex, CustomComponentVertex):
    ...


class FastComponentVertex(FastVertex, ComponentVertex):
    ...

