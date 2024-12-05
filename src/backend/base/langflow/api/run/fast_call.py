from __future__ import annotations

import time
from typing import TYPE_CHECKING, Annotated

import sqlalchemy as sa
from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Request, UploadFile, status

from langflow.api.v1.endpoints import validate_input_and_tweaks
from langflow.api.v1.schemas import (
    InputValueRequest,
    RunResponse,
    SimplifiedAPIRequest,
)
from langflow.exceptions.api import APIException, InvalidChatInputException
from langflow.graph.graph.fast_graph import FastGraph
from langflow.graph.schema import RunOutputs, InterfaceComponentTypes
from langflow.helpers.flow import get_flow_by_id_or_endpoint_name
from langflow.processing.process import process_tweaks, run_graph_internal
from langflow.services.auth.utils import api_key_security, get_current_active_user
from langflow.services.cache.utils import save_uploaded_file, CacheMiss, CACHE_MISS
from langflow.services.database.models.flow import Flow
from langflow.services.database.models.flow.model import FlowRead
from langflow.services.database.models.user.model import User, UserRead
from langflow.services.deps import (
    get_telemetry_service, get_chat_service, get_cache_service,
)
from langflow.services.telemetry.schema import RunPayload
from langflow.services.telemetry.service import TelemetryService


fast_call_router = APIRouter(tags=["Fast"])


async def simple_run_flow(
        flow: Flow,
        input_request: SimplifiedAPIRequest,
        *,
        stream: bool = False,
        api_key_user: User | None = None,
):
    if input_request.input_value is not None and input_request.tweaks is not None:
        validate_input_and_tweaks(input_request)
    try:
        task_result: list[RunOutputs] = []
        user_id = api_key_user.id if api_key_user else None
        flow_id_str = str(flow.id)

        # dhgate fix: graph缓存到cache_service
        flow_update_time = str(flow.updated_at)
        cache_key = f"{flow_id_str}_fast"
        cache_service = get_cache_service()
        graph_cache = cache_service.get(cache_key)
        if True or graph_cache == CACHE_MISS or ('time' in graph_cache and graph_cache['time'] != flow_update_time):
            if flow.data is None:
                msg = f"Flow {flow_id_str} has no data"
                raise ValueError(msg)
            graph_data = flow.data.copy()
            graph_data = process_tweaks(graph_data, input_request.tweaks or {}, stream=stream)
            graph = FastGraph.from_payload(graph_data, flow_id=flow_id_str, user_id=str(user_id), flow_name=flow.name)
            # cache_service.set(cache_key, {'graph': graph, 'time': flow_update_time})
        else:
            graph = graph_cache['graph']
            for _, vertex in graph.vertex_map.items():
                vertex._custom_component._reset_all_output_values()
            graph_data = process_tweaks({'nodes': graph._vertices}, input_request.tweaks or {}, stream=stream)
            graph._vertices = graph_data['nodes']
        inputs = [
            InputValueRequest(components=[], input_value=input_request.input_value, type=input_request.input_type)
        ]
        if input_request.output_component:
            outputs = [input_request.output_component]
        else:
            outputs = [
                vertex.id
                for vertex in graph.vertices
                if input_request.output_type == "debug"
                   or (
                           vertex.is_output
                           and (input_request.output_type == "any" or input_request.output_type in vertex.id.lower())
                   # type: ignore[operator]
                   )
            ]

        task_result, session_id = await run_graph_internal(
            graph=graph,
            flow_id=flow_id_str,
            session_id=input_request.session_id,
            inputs=inputs,
            outputs=outputs,
            stream=stream,
        )

        # dhgate fix: 简化接口输出格式
        for _res in task_result:
            _res.inputs = None
            for o in _res.outputs:
                o.results = None
                o.artifacts = None
                o.logs = None
                o.messages = None

        return RunResponse(outputs=task_result, session_id=session_id)

    except sa.exc.StatementError as exc:
        raise ValueError(str(exc)) from exc


@fast_call_router.post("/fast_run/{flow_id_or_name}", response_model=RunResponse,
                       response_model_exclude_none=True)  # noqa: RUF100, FAST003
async def simplified_run_flow(
        *,
        background_tasks: BackgroundTasks,
        # TODO 每次调用接口，可以不通过get_flow_by_id_or_endpoint_name函数重复查询数据库，而是直接通过缓存获取flow data，进一步优化性能
        flow: Annotated[FlowRead | None, Depends(get_flow_by_id_or_endpoint_name)],
        input_request: SimplifiedAPIRequest | None = None,
        stream: bool = False,
        api_key_user: UserRead = Depends(api_key_security),
        telemetry_service: TelemetryService = Depends(get_telemetry_service),
):
    """Executes a specified flow by ID.

    Executes a specified flow by ID with input customization, performance enhancements through caching,
    and optional data streaming.

    ### Parameters:
    - `db` (Session): Database session for executing queries.
    - `flow_id_or_name` (str): ID or endpoint name of the flow to run.
    - `input_request` (SimplifiedAPIRequest): Request object containing input values, types, output selection, tweaks,
      and session ID.
    - `api_key_user` (User): User object derived from the provided API key, used for authentication.
    - `session_service` (SessionService): Service for managing flow sessions, essential for session reuse and caching.

    ### SimplifiedAPIRequest:
    - `input_value` (Optional[str], default=""): Input value to pass to the flow.
    - `input_type` (Optional[Literal["chat", "text", "any"]], default="chat"): Type of the input value,
      determining how the input is interpreted.
    - `output_type` (Optional[Literal["chat", "text", "any", "debug"]], default="chat"): Desired type of output,
      affecting which components' outputs are included in the response. If set to "debug", all outputs are returned.
    - `output_component` (Optional[str], default=None): Specific component output to retrieve. If provided,
      only the output of the specified component is returned. This overrides the `output_type` parameter.
    - `tweaks` (Optional[Tweaks], default=None): Adjustments to the flow's behavior, allowing for custom execution
      parameters.
    - `session_id` (Optional[str], default=None): An identifier for reusing session data, aiding in performance for
      subsequent requests.


    ### Tweaks
    A dictionary of tweaks to customize the flow execution.
    The tweaks can be used to modify the flow's parameters and components.
    Tweaks can be overridden by the input values.
    You can use Component's `id` or Display Name as key to tweak a specific component
    (e.g., `{"Component Name": {"parameter_name": "value"}}`).
    You can also use the parameter name as key to tweak all components with that parameter
    (e.g., `{"parameter_name": "value"}`).

    ### Returns:
    - A `RunResponse` object containing the execution results, including selected (or all, based on `output_type`)
      outputs of the flow and the session ID, facilitating result retrieval and further interactions in a session
      context.

    ### Raises:
    - HTTPException: 404 if the specified flow ID curl -X 'POST' \

    ### Example:
    ```bash
    curl -X 'POST' \
      'http://<your_server>/run/{flow_id}' \
      -H 'accept: application/json' \
      -H 'Content-Type: application/json' \
      -H 'x-api-key: YOU_API_KEY' \
      -H '
      -d '{
            "input_value": "Sample input",
            "input_type": "chat",
            "output_type": "chat",
            "tweaks": {},
          }'
    ```

    This endpoint provides a powerful interface for executing flows with enhanced flexibility and efficiency,
    supporting a wide range of applications by allowing for dynamic input and output configuration along with
    performance optimizations through session management and caching.
    """
    input_request = input_request if input_request is not None else SimplifiedAPIRequest()
    if flow is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flow not found")
    start_time = time.perf_counter()
    try:
        result = await simple_run_flow(
            flow=flow,
            input_request=input_request,
            stream=stream,
            api_key_user=api_key_user,
        )
        end_time = time.perf_counter()
        background_tasks.add_task(
            telemetry_service.log_package_run,
            RunPayload(runIsWebhook=False, runSeconds=int(end_time - start_time), runSuccess=True, runErrorMessage=""),
        )

    except ValueError as exc:
        background_tasks.add_task(
            telemetry_service.log_package_run,
            RunPayload(
                runIsWebhook=False,
                runSeconds=int(time.perf_counter() - start_time),
                runSuccess=False,
                runErrorMessage=str(exc),
            ),
        )
        if "badly formed hexadecimal UUID string" in str(exc):
            # This means the Flow ID is not a valid UUID which means it can't find the flow
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        if "not found" in str(exc):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        raise APIException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, exception=exc, flow=flow) from exc
    except InvalidChatInputException as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        background_tasks.add_task(
            telemetry_service.log_package_run,
            RunPayload(
                runIsWebhook=False,
                runSeconds=int(time.perf_counter() - start_time),
                runSuccess=False,
                runErrorMessage=str(exc),
            ),
        )
        raise APIException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, exception=exc, flow=flow) from exc

    return result
