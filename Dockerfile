FROM node:lts-bookworm-slim as builder-base-frontend
COPY src/frontend /frontend

RUN cd /frontend && rm -rf build && rm -rf node_modules && rm package-lock.json
RUN cd /frontend && npm install

#ENV NODE_OPTIONS="--max-old-space-size=4096"

RUN cd /frontend && npm run build

FROM python:3.10-slim
WORKDIR /app

RUN apt-get update && apt-get install git -y

COPY src/ ./src
COPY scripts/ ./scripts
COPY pyproject.toml poetry.lock README.md /app/
RUN python -m pip install requests --user && cd ./scripts && python update_dependencies.py
RUN cd /app/ && pip install .

RUN #pip install poetry
RUN #cd /app/ && poetry lock --no-update && poetry install --no-interaction --no-ansi
RUN pip install PyJWT==2.8.0

RUN mkdir /app/langflow
RUN mv /app/src/backend/base/langflow/* /app/langflow
RUN mv /app/src/backend/langflow/version /app/langflow

COPY --from=builder-base-frontend /frontend/build /app/langflow/frontend

ENV LANGFLOW_DATABASE_URL postgresql://dh_aiagent:dh_aiagent@172.22.100.175:5432/dh_aiagent

EXPOSE 80

#CMD [ "uvicorn", "--host", "0.0.0.0", "--port", "80", "--factory", "langflow.main:create_app" ]
CMD [ "python", "-m", "langflow", "run", "--host", "0.0.0.0", "--port", "80"]