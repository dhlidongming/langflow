from datetime import datetime, timedelta
from uuid import UUID

from sqlmodel import select

from sqlmodel.ext.asyncio.session import AsyncSession
from langflow.services.settings.service import SettingsService
from langflow.services.database.models.sso_token import SSOToken


async def get_user_access_token(session: AsyncSession, settings_service: SettingsService, user_id: UUID) -> str:
    from langflow.services.auth import utils as auth_utils
    sso_token = (await session.exec(select(SSOToken).where(SSOToken.user_id == user_id))).first()
    user_access_token = auth_utils.decrypt_api_key(sso_token.access_token, settings_service=settings_service)
    return user_access_token


async def get_refresh_token(session: AsyncSession, settings_service: SettingsService, user_id: UUID) -> str:
    from langflow.services.auth import utils as auth_utils
    sso_token = (await session.exec(select(SSOToken).where(SSOToken.user_id == user_id))).first()
    if sso_token:
        refresh_token = auth_utils.decrypt_api_key(sso_token.refresh_token, settings_service=settings_service)
        return refresh_token
    else:
        return None


async def upsert_access_token(session: AsyncSession, settings_service: SettingsService, user_id: UUID,
                              access_token: str, refresh_token: str, expires_in: int) -> None:
    from langflow.services.auth import utils as auth_utils
    sso_token = (await session.exec(select(SSOToken).where(SSOToken.user_id == user_id))).first()
    if sso_token is None:
        sso_token = SSOToken(
            user_id=user_id,
            access_token=auth_utils.encrypt_api_key(access_token, settings_service=settings_service),
            refresh_token=auth_utils.encrypt_api_key(refresh_token, settings_service=settings_service),
            expires_at=datetime.utcnow() + timedelta(seconds=expires_in)
        )
    else:
        sso_token.access_token = auth_utils.encrypt_api_key(access_token, settings_service=settings_service)
        sso_token.refresh_token = auth_utils.encrypt_api_key(refresh_token, settings_service=settings_service)
        sso_token.expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
    session.add(sso_token)
    await session.commit()
    await session.refresh(sso_token)
