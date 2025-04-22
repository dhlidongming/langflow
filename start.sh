source .venv/bin/activate

#uv sync --frozen --no-editable --all-extras

cd src/backend/base

export DO_NOT_TRACK=True
export LANGFLOW_ACCESS_TOKEN_EXPIRE_SECONDS=86400
export LANGFLOW_AUTO_LOGIN=False
export LANGFLOW_BACKEND_ONLY=False
export LANGFLOW_CACHE_TYPE=memory
export LANGFLOW_COMPONENTS_PATH=langflow/components_dhgate
export LANGFLOW_DATABASE_URL=postgresql://dh_aiagent:dh_aiagent@localhost:5432/dh_aiagent
export LANGFLOW_DATABASE_URL_debug=postgresql://dh_aiagent:dh_aiagent@172.22.100.175:5432/dh_aiagent
export LANGFLOW_DB_LIMIT=10
export LANGFLOW_DEACTIVATE_TRACING=True
export LANGFLOW_FRONTEND_PATH=../../frontend/build
export LANGFLOW_LOG_LEVEL=info
export LANGFLOW_SECRET_KEY="KMXD(2vw\3(wIn9EE6)u"
export LANGFLOW_SUPERUSER=admin
export LANGFLOW_SUPERUSER_PASSWORD=654321
export PYTHONUNBUFFERED=1
export TZ=Asia/Shanghai

nohup python -m langflow.dhgate_deploy_main --log-level debug >> local_debug.log 2>&1 &
