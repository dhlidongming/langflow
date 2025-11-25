# import asyncio
# asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())
import nest_asyncio
nest_asyncio.apply()

import warnings
from pathlib import Path
from pydantic import SecretStr

from multiprocess import cpu_count  # type: ignore
from multiprocess.context import Process  # type: ignore
from rich import print as rprint

from langflow.logging.logger import configure, logger
from langflow.services.deps import get_db_service, get_settings_service, session_scope


def create_app():
    """Create the FastAPI app and include the router."""
    from langflow.main import get_lifespan, FastAPI, setup_sentry, CORSMiddleware, JavaScriptMIMETypeMiddleware, \
        Request, urlencode, os, FastAPIInstrumentor, setup_static_files, HTTPException, HTTPStatus, FileResponse, \
        JSONResponse

    from langflow.utils.version import get_version_info

    __version__ = get_version_info()["version"]

    configure()

    settings_service = get_settings_service()
    settings_service.auth_settings.SECRET_KEY = SecretStr(os.environ.get('LANGFLOW_SECRET_KEY', ''))

    backend_only = os.environ.get('LANGFLOW_BACKEND_ONLY', False)
    timeout = os.environ.get('LANGFLOW_WORKER_TIMEOUT', 300)
    db_limit = os.environ.get('LANGFLOW_DB_LIMIT', 1000)
    components_path = os.environ.get('LANGFLOW_COMPONENTS_PATH', Path(__file__).parent / "components")
    sentry_dsn = os.environ.get('SENTRY_DSN', None)

    settings_service.set("backend_only", backend_only)
    settings_service.set("worker_timeout", timeout)
    settings_service.set("db_limit", db_limit)
    settings_service.set('sentry_dsn', sentry_dsn)
    settings_service.settings.update_settings(components_path=components_path)

    lifespan = get_lifespan(version=__version__, fix_migration=False)
    app = FastAPI(lifespan=lifespan, title="Langflow", version=__version__)
    setup_sentry(app)
    origins = ["*"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(JavaScriptMIMETypeMiddleware)

    @app.middleware("http")
    async def flatten_query_string_lists(request: Request, call_next):
        flattened: list[tuple[str, str]] = []
        for key, value in request.query_params.multi_items():
            flattened.extend((key, entry) for entry in value.split(","))

        request.scope["query_string"] = urlencode(flattened, doseq=True).encode("utf-8")

        return await call_next(request)

    settings = get_settings_service().settings
    if prome_port_str := os.environ.get("LANGFLOW_PROMETHEUS_PORT"):
        # set here for create_app() entry point
        prome_port = int(prome_port_str)
        if prome_port > 0 or prome_port < 65535:
            rprint(f"[bold green]Starting Prometheus server on port {prome_port}...[/bold green]")
            settings.prometheus_enabled = True
            settings.prometheus_port = prome_port
        else:
            raise ValueError(f"Invalid port number {prome_port_str}")

    if settings.prometheus_enabled:
        from prometheus_client import start_http_server  # type: ignore

        start_http_server(settings.prometheus_port)

    from langflow.api import health_check_router, log_router, router
    app.include_router(router)
    app.include_router(health_check_router)
    app.include_router(log_router)

    @app.exception_handler(Exception)
    async def exception_handler(request: Request, exc: Exception):
        if isinstance(exc, HTTPException):
            logger.error(f"HTTPException: {exc.detail}")
            return JSONResponse(
                status_code=exc.status_code,
                content={"message": str(exc.detail)},
            )
        else:
            logger.error(f"unhandled error: {exc}")
            return JSONResponse(
                status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
                content={"message": str(exc)},
            )

    FastAPIInstrumentor.instrument_app(app)

    path = os.environ.get('LANGFLOW_FRONTEND_PATH', None)
    static_files_dir: Path | None = Path(path) if path else None
    setup_static_files(app, static_files_dir)

    return app


if __name__ == '__main__':
    import uvicorn

    uvicorn.run(
        "langflow.dhgate_deploy_main:create_app",
        host="127.0.0.1",
        port=7860,
        workers=0, # worker > 0会导致启动多个进程，调试设置断点需要重启才能生效
        log_level="error",
        reload=False,
        loop="asyncio",
    )