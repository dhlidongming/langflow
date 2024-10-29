#!/bin/bash

if [ -z "$DEPLOY_ENV_CODE" ]; then
    echo "DEPLOY_ENV_CODE is not set"
fi

if [ "$DEPLOY_ENV_CODE" = "qa" ]; then
    export SENTRY_ENVIRONMENT = "$DEPLOY_ENV_CODE"
    export LANGFLOW_DATABASE_URL="postgresql://dh_aiagent:dh_aiagent@172.22.100.175:5432/dh_aiagent"
    export LANGFLOW_SECRET_KEY="KMXD(2vw\3(wIn9EE6)u"
elif [ "$DEPLOY_ENV_CODE" = "prod-jxq-multilang" ]; then
    export SENTRY_ENVIRONMENT = "$DEPLOY_ENV_CODE"
    export LANGFLOW_DATABASE_URL="postgresql://dh_aiagent:MQUI6VS48D4es5ZzFlHK@172.19.100.68:5432/dh_aiagent"
    export LANGFLOW_SECRET_KEY="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
else
    echo "local debug"
fi

cd langflow && alembic upgrade head && cd .. # alembic migrate in new environment

uvicorn --host 0.0.0.0 --port 80 --factory langflow.dhgate_deploy_main:create_app --loop asyncio
