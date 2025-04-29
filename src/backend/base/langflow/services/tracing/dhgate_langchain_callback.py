"""
 取消了LangChainInstrumentor的单例模式，并支持传入root_span，将langchain调用trace写入到langflow工作流的span中。
 TODO 但是并发调用仍然存在问题：目前的callback是通过直接包装langchain_core.callbacks模块来实现的，因此并发调用时会覆盖_tracer，导致写入到错误的span中
"""

from openinference.instrumentation.langchain._tracer import OpenInferenceTracer, _as_utc_nano, _DictWithLock, \
    audit_timing, _update_span
import wrapt  # type: ignore
from langchain_core.tracers.schemas import Run
from opentelemetry import context as context_api
from opentelemetry import trace as trace_api
from opentelemetry.context import _SUPPRESS_INSTRUMENTATION_KEY, get_value
from opentelemetry.trace import Span
from typing import Any, Dict
from uuid import UUID
from threading import RLock


class MyOpenInferenceTracer(OpenInferenceTracer):
    def __init__(
            self,
            tracer: trace_api.Tracer,
            separate_trace_from_runtime_context: bool,
            root_span,
            *args: Any,
            **kwargs: Any,
    ) -> None:
        """Initialize the OpenInferenceTracer.

        Args:
            tracer (trace_api.Tracer): The OpenTelemetry tracer for creating spans.
            separate_trace_from_runtime_context (bool): When True, always start a new trace for each
                span without a parent, isolating it from any existing trace in the runtime context.
            *args (Any): Positional arguments for BaseTracer.
            **kwargs (Any): Keyword arguments for BaseTracer.
        """
        from openinference.instrumentation.langchain._tracer import BaseTracer as _BaseTracer
        _BaseTracer.__init__(self, *args, **kwargs)
        if TYPE_CHECKING:
            # check that `run_map` still exists in parent class
            assert self.run_map
        self.run_map = _DictWithLock[str, Run](self.run_map)
        self._tracer = tracer
        self._separate_trace_from_runtime_context = separate_trace_from_runtime_context
        self._spans_by_run: Dict[UUID, Span] = _DictWithLock[UUID, Span]()
        self._lock = RLock()  # handlers may be run in a thread by langchain

        self.root_span = root_span

    @audit_timing  # type: ignore
    def _start_trace(self, run: Run) -> None:
        self.run_map[str(run.id)] = run
        if context_api.get_value(_SUPPRESS_INSTRUMENTATION_KEY):
            return
        with self._lock:
            parent_context = (
                trace_api.set_span_in_context(parent)
                if (parent_run_id := run.parent_run_id)
                   and (parent := self._spans_by_run.get(parent_run_id))
                else (context_api.Context() if self._separate_trace_from_runtime_context else None)
            )
        if parent_context is None and self.root_span is not None:
            parent_context = trace_api.set_span_in_context(self.root_span)
        # We can't use real time because the handler may be
        # called in a background thread.
        start_time_utc_nano = _as_utc_nano(run.start_time)
        span = self._tracer.start_span(
            name=run.name,
            context=parent_context,
            start_time=start_time_utc_nano,
        )

        # The following line of code is commented out to serve as a reminder that in a system
        # of callbacks, attaching the context can be hazardous because there is no guarantee
        # that the context will be detached. An error could happen between callbacks leaving
        # the context attached forever, and all future spans will use it as parent. What's
        # worse is that the error could have also prevented the span from being exported,
        # leaving all future spans as orphans. That is a very bad scenario.
        # token = context_api.attach(context)
        with self._lock:
            self._spans_by_run[run.id] = span

    @audit_timing  # type: ignore
    def _end_trace(self, run: Run) -> None:
        self.run_map.pop(str(run.id), None)
        if context_api.get_value(_SUPPRESS_INSTRUMENTATION_KEY):
            return
        span = self._spans_by_run.pop(run.id, None)
        if span:
            try:
                _update_span(span, run)
            except Exception:
                print("Failed to update span with run data.")
            # We can't use real time because the handler may be
            # called in a background thread.
            end_time_utc_nano = _as_utc_nano(run.end_time) if run.end_time else None
            span.end(end_time=end_time_utc_nano)


from openinference.instrumentation.langchain import LangChainInstrumentor
from typing import TYPE_CHECKING, Any, Callable, Collection, List, Optional
from openinference.instrumentation import OITracer, TraceConfig
from openinference.instrumentation.langchain.package import _instruments
from openinference.instrumentation.langchain.version import __version__
from wrapt import wrap_function_wrapper  # type: ignore
from openinference.instrumentation.langchain import _BaseCallbackManagerInit


class MyLangChainInstrumentor(LangChainInstrumentor):
    def __new__(cls, *args, **kwargs):
        return object.__new__(cls)

    def _instrument(self, **kwargs: Any) -> None:
        import langchain_core

        from openinference.instrumentation.langchain._tracer import OpenInferenceTracer

        if not (tracer := kwargs.get("tracer")):
            raise ValueError("tracer must be provided")
        self._tracer: Optional[OpenInferenceTracer] = MyOpenInferenceTracer(
            tracer,
            bool(kwargs.get("separate_trace_from_runtime_context")),
            root_span=kwargs.get("root_span")
        )
        self._original_callback_manager_init = langchain_core.callbacks.BaseCallbackManager.__init__
        wrap_function_wrapper(
            module="langchain_core.callbacks",
            name="BaseCallbackManager.__init__",
            wrapper=_BaseCallbackManagerInit(self._tracer),
        )
