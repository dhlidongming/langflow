from uuid import UUID

from langflow.custom import Component
from langflow.events.event_manager import EventManager
from langflow.graph import Vertex, InterfaceVertex, StateVertex, CustomComponentVertex
from loguru import logger

from langflow.graph.vertex.types import ComponentVertex
from langflow.interface import initialize


class FastVertex(Vertex):
    # TODO 可以考虑重写get_result函数，后台记录日志，不影响结果返回。
    async def _build(
            self,
            fallback_to_env_vars,
            user_id=None,
            event_manager: EventManager | None = None,
    ):
        """Initiate the build process."""
        logger.debug(f"Building {self.display_name}")
        await self._build_each_vertex_in_params_dict()

        if self.base_type is None:
            msg = f"Base type for vertex {self.display_name} not found"
            raise ValueError(msg)

        if not self._custom_component:
            custom_component, custom_params = await initialize.loading.instantiate_class(
                user_id=user_id, vertex=self, event_manager=event_manager
            )
        else:
            custom_component = self._custom_component
            if isinstance(self._custom_component, Component):
                custom_component.set_event_manager(event_manager)
            custom_params = initialize.loading.get_params(self.params)

        # dhgate fix: 取消节点的tracing service
        custom_component._tracing_service = None
        # dhgate fix: 避免节点的custom_repr函数执行
        custom_component.custom_repr = lambda *args: ""

        await self._build_results(
            custom_component=custom_component,
            custom_params=custom_params,
            fallback_to_env_vars=fallback_to_env_vars,
        )

        self._validate_built_object()

        self._built = True

    def _log_transaction_async(
            self, flow_id: str | UUID, source: Vertex, status, target: Vertex | None = None, error=None
    ) -> None:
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

