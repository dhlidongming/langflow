from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from langflow.graph.schema import RunOutputs
from langflow.helpers.flow import load_flow, find_flow
from langflow.schema.schema import INPUT_FIELD_NAME
from langflow.services.cache.utils import CACHE_MISS
from langflow.services.database.models import Flow
from langflow.services.deps import get_settings_service, session_scope, get_cache_service

if TYPE_CHECKING:
    from langflow.graph.graph.fast_graph import FastGraph


async def load_flow_fast(
    user_id: str, flow_id: str | None = None, flow_name: str | None = None, tweaks: dict | None = None
) -> FastGraph:
    from langflow.graph.graph.base import Graph
    from langflow.processing.process import process_tweaks

    if not flow_id and not flow_name:
        msg = "Flow ID or Flow Name is required"
        raise ValueError(msg)
    if not flow_id and flow_name:
        flow_id = find_flow(flow_name, user_id)
        if not flow_id:
            msg = f"Flow {flow_name} not found"
            raise ValueError(msg)

    with session_scope() as session:
        graph_data = flow.data if (flow := session.get(Flow, flow_id)) else None
    if not graph_data:
        msg = f"Flow {flow_id} not found"
        raise ValueError(msg)
    if tweaks:
        graph_data = process_tweaks(graph_data=graph_data, tweaks=tweaks)

    # dhgate fix: graph缓存到cache_service
    flow_id_str = str(flow.id)
    flow_update_time = str(flow.updated_at)
    cache_key = f"{flow_id_str}_tool_fast"
    cache_service = get_cache_service()
    graph_cache = cache_service.get(cache_key)
    if graph_cache == CACHE_MISS or ('time' in graph_cache and graph_cache['time'] != flow_update_time):
        if flow.data is None:
            msg = f"Flow {flow_id_str} has no data"
            raise ValueError(msg)
        graph = FastGraph.from_payload(graph_data, flow_id=flow_id, user_id=user_id)
        cache_service.set(cache_key, {'graph': graph, 'time': flow_update_time})
    else:
        graph = graph_cache['graph']
        for _, vertex in graph.vertex_map.items():
            vertex._custom_component._reset_all_output_values()
        graph._vertices = graph_data['nodes']
    return graph


async def fast_run_flow(
    inputs: dict | list[dict] | None = None,
    tweaks: dict | None = None,
    flow_id: str | None = None,
    flow_name: str | None = None,
    output_type: str | None = "chat",
    user_id: str | None = None,
    run_id: str | None = None,
) -> list[RunOutputs]:
    if user_id is None:
        msg = "Session is invalid"
        raise ValueError(msg)
    graph = await load_flow_fast(user_id, flow_id, flow_name, tweaks)
    if run_id:
        graph.set_run_id(UUID(run_id))

    if inputs is None:
        inputs = []
    if isinstance(inputs, dict):
        inputs = [inputs]
    inputs_list = []
    inputs_components = []
    types = []
    for input_dict in inputs:
        inputs_list.append({INPUT_FIELD_NAME: cast(str, input_dict.get("input_value"))})
        inputs_components.append(input_dict.get("components", []))
        types.append(input_dict.get("type", "chat"))

    outputs = [
        vertex.id
        for vertex in graph.vertices
        if output_type == "debug"
        or (
            vertex.is_output and (output_type == "any" or output_type in vertex.id.lower())  # type: ignore[operator]
        )
    ]

    fallback_to_env_vars = get_settings_service().settings.fallback_to_env_var

    return await graph.arun(
        inputs_list,
        outputs=outputs,
        inputs_components=inputs_components,
        types=types,
        fallback_to_env_vars=fallback_to_env_vars,
    )