import httpx
from uuid import UUID
from langflow.services.deps import get_settings_service, get_db_service
from langflow.services.database.models.sso_token import get_user_access_token as get_user_access_token_from_db


async def get_tenant_access_token(timeout=5) -> str:
    app_id = 'cli_a792e295dec2d00e'
    app_secret = 'qUgHltCdiYvz5p6gjYoVgbmpI7WJ7d7m'
    req_body = {
        'app_id': app_id,
        'app_secret': app_secret,
    }
    async with httpx.AsyncClient() as client:
        response = await client.request('POST', 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
                                        json=req_body, timeout=timeout)
        try:
            result = response.json()
            return result['tenant_access_token']
        except Exception as e:
            raise ValueError(result)


async def get_user_access_token(user_id: UUID) -> str:
    async with get_db_service().with_async_session() as db:
        user_access_token = await get_user_access_token_from_db(db, get_settings_service(), user_id)
    return user_access_token
