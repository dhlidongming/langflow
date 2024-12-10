import asyncio
import uuid
from collections import deque

from langflow.events.event_manager import EventManager
from langflow.exceptions.component import ComponentBuildException
from langflow.graph.graph.base import Graph
from langflow.graph.graph.schema import VertexBuildResult
from langflow.graph.vertex.schema import NodeData
from loguru import logger

from langflow.services.cache.utils import CacheMiss, CACHE_MISS
from langflow.services.chat.schema import GetCache, SetCache
from langflow.services.deps import get_chat_service, get_cache_service
from langflow.graph.vertex.fast_vertex import *


class FastGraph(Graph):
    async def _instantiate_components_in_vertices(self) -> None:
        """Instantiates the components in the vertices."""
        # dhgate fix: graph缓存到cache_service
        cache_key = f"{self.flow_id}_fast"
        cache_service = get_cache_service()
        graph_cache = cache_service.get(cache_key)
        if graph_cache == CACHE_MISS or ('time' in graph_cache and graph_cache['time'] != self.flow_update_time):
            for vertex in self.vertices:
                await vertex.instantiate_component(self.user_id)
            vertex_components = {i.id: i._custom_component for i in self.vertices}
            cache_service.set(cache_key, {'vertex_components': vertex_components, 'time': self.flow_update_time})
        else:
            vertex_components = graph_cache['vertex_components']
            for vertex in self.vertices:
                if vertex.id in vertex_components:
                    vertex._custom_component = vertex_components[vertex.id]
                    vertex._custom_component._reset_all_output_values()
                else:
                    await vertex.instantiate_component(self.user_id)

    @classmethod
    def from_payload(
        cls,
        payload: dict,
        flow_id: str | None = None,
        flow_name: str | None = None,
        user_id: str | None = None,
        flow_update_time: str | None = None,
    ) -> Graph:
        # dhgate fix: graph缓存到cache_service
        if "data" in payload:
            payload = payload["data"]
        try:
            vertices = payload["nodes"]
            edges = payload["edges"]
            graph = cls(flow_id=flow_id, flow_name=flow_name, user_id=user_id)
            graph.flow_update_time = flow_update_time
            graph.add_nodes_and_edges(vertices, edges)
        except KeyError as exc:
            logger.exception(exc)
            if "nodes" not in payload and "edges" not in payload:
                msg = f"Invalid payload. Expected keys 'nodes' and 'edges'. Found {list(payload.keys())}"
                raise ValueError(msg) from exc

            msg = f"Error while creating graph from payload: {exc}"
            raise ValueError(msg) from exc
        else:
            return graph

    def _create_vertex(self, frontend_data: NodeData):
        vertex_data = frontend_data["data"]
        vertex_type: str = vertex_data["type"]
        vertex_base_type: str = vertex_data["node"]["template"]["_type"]
        if "id" not in vertex_data:
            msg = f"Vertex data for {vertex_data['display_name']} does not contain an id"
            raise ValueError(msg)

        VertexClass = self._get_vertex_class(vertex_type, vertex_base_type, vertex_data["id"])

        FastVertexClassName = "Fast" + VertexClass.__name__
        if FastVertexClassName in globals():
            VertexClass = globals()[FastVertexClassName]
        else:
            logger.error(f'cannot find Fast version of {VertexClass.__name__}, use origin version')

        vertex_instance = VertexClass(frontend_data, graph=self)
        vertex_instance.set_top_level(self.top_level_vertices)
        return vertex_instance

    async def build_vertex(
            self,
            vertex_id: str,
            *,
            get_cache: GetCache | None = None,
            set_cache: SetCache | None = None,
            inputs_dict: dict[str, str] | None = None,
            files: list[str] | None = None,
            user_id: str | None = None,
            fallback_to_env_vars: bool = False,
            event_manager: EventManager | None = None,
    ) -> VertexBuildResult:
        vertex = self.get_vertex(vertex_id)
        self.run_manager.add_to_vertices_being_run(vertex_id)
        try:
            params = ""
            should_build = False
            if not vertex.frozen:
                should_build = True
            else:
                # Check the cache for the vertex
                if get_cache is not None:
                    cached_result = await get_cache(key=vertex.id)
                else:
                    cached_result = None
                if isinstance(cached_result, CacheMiss):
                    should_build = True
                else:
                    try:
                        cached_vertex_dict = cached_result["result"]
                        # Now set update the vertex with the cached vertex
                        vertex._built = cached_vertex_dict["_built"]
                        vertex.artifacts = cached_vertex_dict["artifacts"]
                        vertex._built_object = cached_vertex_dict["_built_object"]
                        vertex._built_result = cached_vertex_dict["_built_result"]
                        vertex._data = cached_vertex_dict["_data"]
                        vertex.results = cached_vertex_dict["results"]
                        try:
                            vertex._finalize_build()
                            if vertex.result is not None:
                                vertex.result.used_frozen_result = True
                        except Exception:  # noqa: BLE001
                            logger.opt(exception=True).debug("Error finalizing build")
                            should_build = True
                    except KeyError:
                        should_build = True

            if should_build:
                await vertex.build(
                    user_id=user_id,
                    inputs=inputs_dict,
                    fallback_to_env_vars=fallback_to_env_vars,
                    files=files,
                    event_manager=event_manager,
                )

                # dhgate fix: 不再cache
                # if set_cache is not None:
                #     vertex_dict = {
                #         "_built": vertex._built,
                #         "results": vertex.results,
                #         "artifacts": vertex.artifacts,
                #         "_built_object": vertex._built_object,
                #         "_built_result": vertex._built_result,
                #         "_data": vertex._data,
                #     }
                #
                #     await set_cache(key=vertex.id, data=vertex_dict)

        except Exception as exc:
            if not isinstance(exc, ComponentBuildException):
                logger.exception("Error building Component")
            raise

        if vertex.result is not None:
            # dhgate fix: 不再设置params
            # params = f"{vertex._built_object_repr()}{params}"
            valid = True
            result_dict = vertex.result
            artifacts = vertex.artifacts
        else:
            msg = f"Error building Component: no result found for vertex {vertex_id}"
            raise ValueError(msg)

        return VertexBuildResult(
            result_dict=result_dict, params=params, valid=valid, artifacts=artifacts, vertex=vertex
        )

    async def process(self, *, fallback_to_env_vars: bool, start_component_id: str | None = None) -> Graph:
        """Processes the graph with vertices in each layer run in parallel."""
        first_layer = self.sort_vertices(start_component_id=start_component_id)

        vertex_task_run_count: dict[str, int] = {}
        to_process = deque(first_layer)
        layer_index = 0
        chat_service = get_chat_service()

        run_id = uuid.uuid4()
        self.set_run_id(run_id)
        # dhgate fix: 通过取消TracingService,优化性能
        # graph.set_run_name()
        # await graph.initialize_run()

        lock = chat_service.async_cache_locks[self.run_id]
        while to_process:
            current_batch = list(to_process)  # Copy current deque items to a list
            to_process.clear()  # Clear the deque for new items
            tasks = []
            for vertex_id in current_batch:
                vertex = self.get_vertex(vertex_id)
                task = asyncio.create_task(
                    self.build_vertex(
                        vertex_id=vertex_id,
                        user_id=self.user_id,
                        inputs_dict={},
                        fallback_to_env_vars=fallback_to_env_vars,
                        get_cache=chat_service.get_cache,
                        set_cache=chat_service.set_cache,
                    ),
                    name=f"{vertex.display_name} Run {vertex_task_run_count.get(vertex_id, 0)}",
                )
                tasks.append(task)
                vertex_task_run_count[vertex_id] = vertex_task_run_count.get(vertex_id, 0) + 1

            try:
                next_runnable_vertices = await self._execute_tasks(tasks, lock=lock)
            except Exception:
                logger.exception(f"Error executing tasks in layer {layer_index}")
                raise
            if not next_runnable_vertices:
                break
            to_process.extend(next_runnable_vertices)
            layer_index += 1
