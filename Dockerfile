FROM node:lts-bookworm-slim as builder-base-frontend
COPY src/frontend /frontend

RUN cd /frontend && rm -rf build && rm -rf node_modules && rm package-lock.json
RUN cd /frontend && npm install --registry=https://registry.npmmirror.com

#ENV NODE_OPTIONS="--max-old-space-size=4096"

RUN cd /frontend && npm run build

FROM ghcr.io/astral-sh/uv:python3.12-bookworm AS builder

ENV TZ=Asia/Shanghai

WORKDIR /app

# Enable bytecode compilation
ENV UV_COMPILE_BYTECODE=1

RUN apt-get update \
    && apt-get install --no-install-recommends -y \
    # deps for building python deps
    build-essential \
    # gcc
    gcc \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /root/.pip \
    && echo "[global]\nindex-url = https://pypi.tuna.tsinghua.edu.cn/simple\ntrusted-host = pypi.tuna.tsinghua.edu.cn" > /root/.pip/pip.conf

COPY pyproject.toml uv.lock README.md /app/
RUN mkdir ./src
COPY src/backend ./src/backend

RUN #uv lock
RUN uv sync --frozen --no-editable
RUN uv pip install "PyJWT==2.8.0"
RUN uv pip install "casdoor>=1.2.0"
RUN uv pip install "itsdangerous>=2.0.0"
RUN uv pip install "python-cas>=1.5.0"
RUN uv pip install "apscheduler"
RUN uv pip install "psycopg"
RUN uv pip install "psycopg2-binary"
RUN uv pip uninstall ibm-watsonx-ai langchain-ibm # kubernetes-31.0.0.dist-info 的 METADATA 缺失 Name, 导致 importlib.metadata 返回 None,被 IBM 组件触发, 删除ibm相关组件

RUN mv ./src/backend/base/langflow ./
RUN mv ./src/backend/langflow/version ./langflow/

COPY --from=builder-base-frontend /frontend/build ./langflow/frontend

ENV LANGFLOW_AUTO_LOGIN False
ENV LANGFLOW_HOST=0.0.0.0
ENV LANGFLOW_PORT=80
#ENV LANGFLOW_PROMETHEUS_PORT=9090
ENV DO_NOT_TRACK=True
ENV LANGFLOW_DB_LIMIT=10
ENV LANGFLOW_DEACTIVATE_TRACING=False
ENV ARIZE_PHOENIX_BATCH=True

EXPOSE 80
EXPOSE 9090

RUN rm uv.lock* README.md pyproject.toml*
RUN rm -r src
RUN rm -f langflow/langflow.db*

ENV OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
ENV no_proxy=*
ENV LANGFLOW_FRONTEND_PATH=/app/langflow/frontend/
ENV LANGFLOW_LOG_LEVEL=info
ENV UVICORN_WORKERS=3
ENV LANGFLOW_WORKER_TIMEOUT=3600
ENV LANGFLOW_ACCESS_TOKEN_EXPIRE_SECONDS=86400
ENV LANGFLOW_COMPONENTS_PATH=langflow/components_dhgate
ENV SENTRY_DSN="https://a72c2a7c7806a8f3c08d922f2eef4627@sentry.dhgate.com/3047"
ENV LANGFLOW_PRETTY_LOGS=false

RUN mkdir doc_web_index

ENV PATH="/app/.venv/bin:$PATH"

COPY entrypoint.sh ./
RUN chmod +x entrypoint.sh
CMD [ "./entrypoint.sh" ]

#CMD [ "gunicorn", "langflow.dhgate_deploy_main:create_app", "-c", "gunicorn_config.py" ]
#CMD [ "uvicorn", "--host", "0.0.0.0", "--port", "80", "--factory", "langflow.dhgate_deploy_main:create_app", "--loop", "asyncio" ]
#CMD [ "python", "-m", "langflow", "run", "--timeout", "3600"]