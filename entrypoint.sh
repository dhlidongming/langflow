#!/bin/bash

if [ -z "$DEPLOY_ENV_CODE" ]; then
    echo "DEPLOY_ENV_CODE is not set"
fi

if [ "$DEPLOY_ENV_CODE" = "qa" ]; then
    export SENTRY_ENVIRONMENT="$DEPLOY_ENV_CODE"
    export LANGFLOW_DATABASE_URL="postgresql://dh_aiagent:dh_aiagent@172.22.100.175:5432/dh_aiagent"
    export LANGFLOW_SECRET_KEY="KMXD(2vw\3(wIn9EE6)u"
    export LANGFLOW_SUPERUSER=admin
    export LANGFLOW_SUPERUSER_PASSWORD="KMXD(2vw\3(wIn9EE6)u"
    export LANGFLOW_EVENT_DELIVERY="direct"
    export LANGFLOW_CACHE_TYPE="redis"
    export LANGFLOW_REDIS_HOST="172.22.40.226"
    export LANGFLOW_REDIS_PORT="6106"
    export PHOENIX_API_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiJBcGlLZXk6MSJ9.gmq2DFZ3QpaJdKXr0mraRQAbp64H_Pv7P2oh6l72tMk
    export PHOENIX_COLLECTOR_ENDPOINT=http://dhgate-llmphoenix-service.dhgate
elif [ "$DEPLOY_ENV_CODE" = "prod-jxq-multilang" ]; then
    export SENTRY_ENVIRONMENT="$DEPLOY_ENV_CODE"
    export LANGFLOW_DATABASE_URL="postgresql://dh_aiagent:MQUI6VS48D4es5ZzFlHK@172.19.100.68:5432/dh_aiagent"
    export LANGFLOW_SECRET_KEY="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
    export LANGFLOW_SUPERUSER=admin
    export LANGFLOW_SUPERUSER_PASSWORD="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
    export LANGFLOW_EVENT_DELIVERY="direct"
    export LANGFLOW_CACHE_TYPE="redis"
    export LANGFLOW_REDIS_HOST="172.19.40.98"
    export LANGFLOW_REDIS_PORT="6002"
    export PHOENIX_API_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiJBcGlLZXk6MSJ9.gmq2DFZ3QpaJdKXr0mraRQAbp64H_Pv7P2oh6l72tMk
    export PHOENIX_COLLECTOR_ENDPOINT=http://dhgate-llmphoenix-service.dhgate
elif [ "$DEPLOY_ENV_CODE" = "prod-jxq-rw" ]; then
    export SENTRY_ENVIRONMENT="$DEPLOY_ENV_CODE"
    export LANGFLOW_DATABASE_URL="postgresql://dh_aiagent:MQUI6VS48D4es5ZzFlHK@172.19.100.68:5432/dh_aiagent"
    export LANGFLOW_SECRET_KEY="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
    export LANGFLOW_SUPERUSER=admin
    export LANGFLOW_SUPERUSER_PASSWORD="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
    export LANGFLOW_EVENT_DELIVERY="direct"
    export LANGFLOW_CACHE_TYPE="redis"
    export LANGFLOW_REDIS_HOST="172.19.40.98"
    export LANGFLOW_REDIS_PORT="6002"
    export PHOENIX_API_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiJBcGlLZXk6MSJ9.gmq2DFZ3QpaJdKXr0mraRQAbp64H_Pv7P2oh6l72tMk
    export PHOENIX_COLLECTOR_ENDPOINT=http://llmtrace.dhgateinternal.com
elif [ "$DEPLOY_ENV_CODE" = "prod-jxq-r" ]; then
    export SENTRY_ENVIRONMENT="$DEPLOY_ENV_CODE"
    export LANGFLOW_DATABASE_URL="postgresql://dh_aiagent:MQUI6VS48D4es5ZzFlHK@172.19.100.68:5432/dh_aiagent"
    export LANGFLOW_SECRET_KEY="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
    export LANGFLOW_SUPERUSER=admin
    export LANGFLOW_SUPERUSER_PASSWORD="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
    export LANGFLOW_EVENT_DELIVERY="direct"
    export LANGFLOW_CACHE_TYPE="redis"
    export LANGFLOW_REDIS_HOST="172.19.40.98"
    export LANGFLOW_REDIS_PORT="6002"
    export PHOENIX_API_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiJBcGlLZXk6MSJ9.gmq2DFZ3QpaJdKXr0mraRQAbp64H_Pv7P2oh6l72tMk
    export PHOENIX_COLLECTOR_ENDPOINT=http://llmtrace.dhgateinternal.com
elif [ "$DEPLOY_ENV_CODE" = "canary" ]; then
    export SENTRY_ENVIRONMENT="$DEPLOY_ENV_CODE"
    export LANGFLOW_DATABASE_URL="postgresql://dh_aiagent:MQUI6VS48D4es5ZzFlHK@172.19.100.68:5432/dh_aiagent"
    export LANGFLOW_SECRET_KEY="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
    export LANGFLOW_SUPERUSER=admin
    export LANGFLOW_SUPERUSER_PASSWORD="J39V!CElgQVO.Xt06csj\*/_H7IGx&T"
    export LANGFLOW_EVENT_DELIVERY="direct"
    export LANGFLOW_CACHE_TYPE="redis"
    export LANGFLOW_REDIS_HOST="172.19.40.98"
    export LANGFLOW_REDIS_PORT="6002"
    export PHOENIX_API_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiJBcGlLZXk6MSJ9.gmq2DFZ3QpaJdKXr0mraRQAbp64H_Pv7P2oh6l72tMk
    export PHOENIX_COLLECTOR_ENDPOINT=http://llmtrace.dhgateinternal.com
else
    export SENTRY_ENVIRONMENT="development"
    export LANGFLOW_DATABASE_URL="postgresql://dh_aiagent:dh_aiagent@host.docker.internal:5432/dh_aiagent"
    export LANGFLOW_SECRET_KEY="KMXD(2vw\3(wIn9EE6)u"
    export LANGFLOW_SUPERUSER=admin
    export LANGFLOW_SUPERUSER_PASSWORD="654321"
    export LANGFLOW_EVENT_DELIVERY="direct"
    export LANGFLOW_CACHE_TYPE="redis"
    export LANGFLOW_REDIS_HOST="host.docker.internal"
    export LANGFLOW_REDIS_PORT="6379"
    export PHOENIX_API_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJqdGkiOiJBcGlLZXk6MSJ9.gmq2DFZ3QpaJdKXr0mraRQAbp64H_Pv7P2oh6l72tMk
    export PHOENIX_COLLECTOR_ENDPOINT=http://llmtrace-qa.dhgateinternal.com
    echo "local debug"
fi

uvicorn --host 0.0.0.0 --port 80 --factory langflow.dhgate_deploy_main:create_app --loop asyncio
