from uuid import UUID
from langflow.services.deps import get_settings_service, get_db_service
from langflow.services.database.models.sso_token import get_user_access_token as get_user_access_token_from_db


async def get_user_access_token(user_id: UUID) -> str:
    async with get_db_service().with_async_session() as db:
        user_access_token = await get_user_access_token_from_db(db, get_settings_service(), user_id)
    return user_access_token
