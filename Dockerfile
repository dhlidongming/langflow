FROM node:lts-bookworm-slim as builder-base-frontend
COPY src/frontend /frontend

RUN cd /frontend && rm -rf build && rm -rf node_modules && rm package-lock.json
RUN cd /frontend && npm install

#ENV NODE_OPTIONS="--max-old-space-size=4096"

RUN cd /frontend && npm run build

FROM python:3.10-slim
WORKDIR /app

RUN apt-get update && apt-get install git -y

COPY pyproject.toml poetry.lock README.md /app/
RUN mkdir ./src
COPY src/backend ./src/backend

ENV POETRY_VIRTUALENVS_CREATE=false
RUN pip install poetry
RUN poetry lock --no-update && poetry install --no-interaction --no-ansi
RUN pip install PyJWT==2.8.0

RUN mv ./src/backend/base/langflow ./
RUN mv ./src/backend/langflow/version ./langflow/

COPY --from=builder-base-frontend /frontend/build ./langflow/frontend

ENV LANGFLOW_DATABASE_URL postgresql://dh_aiagent:dh_aiagent@172.22.100.175:5432/dh_aiagent
ENV LANGFLOW_AUTO_LOGIN False
ENV LANGFLOW_HOST=0.0.0.0
ENV LANGFLOW_PORT=80
#ENV LANGFLOW_PROMETHEUS_PORT=9090
ENV DO_NOT_TRACK=True
ENV LANGFLOW_DB_LIMIT=10

EXPOSE 80
EXPOSE 9090

RUN rm poetry.lock* README.md pyproject.toml*
RUN rm -r src
RUN rm -f langflow/langflow.db*

ENV OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
ENV no_proxy=*
ENV LANGFLOW_FRONTEND_PATH=/app/langflow/frontend/
ENV LANGFLOW_LOG_LEVEL=debug
ENV UVICORN_WORKERS=4
ENV LANGFLOW_WORKER_TIMEOUT=3600
ENV LANGFLOW_COMPONENTS_PATH=langflow/components_dhgate
ENV LANGFLOW_SECRET_KEY="KMXD(2vw\3(wIn9EE6)u"
ENV SENTRY_DSN="https://a72c2a7c7806a8f3c08d922f2eef4627@sentry.dhgate.com/3047"

RUN mkdir doc_web_index

CMD [ "uvicorn", "--host", "0.0.0.0", "--port", "80", "--factory", "langflow.dagate_deploy_main:create_app", "--loop", "asyncio" ]
#CMD [ "python", "-m", "langflow", "run", "--timeout", "3600"]