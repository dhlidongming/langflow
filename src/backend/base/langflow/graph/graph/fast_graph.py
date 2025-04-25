import asyncio
import uuid
from collections import deque

from langflow.events.event_manager import EventManager
from langflow.exceptions.component import ComponentBuildError
from langflow.graph.graph.base import Graph
from langflow.graph.graph.schema import VertexBuildResult
from langflow.graph.vertex.schema import NodeData
from loguru import logger

from langflow.services.cache.utils import CacheMiss, CACHE_MISS
from langflow.services.chat.schema import GetCache, SetCache
from langflow.services.deps import get_chat_service, get_cache_service
from langflow.graph.vertex.fast_vertex import *


class FastGraph(Graph):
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
                            vertex.finalize_build()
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
            if not isinstance(exc, ComponentBuildError):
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
