import traceback
import uuid

import requests
from casdoor import CasdoorSDK
from fastapi import APIRouter, Depends, Form, Response
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi import FastAPI, HTTPException
import urllib.parse
import json
from cas import CASClient
import jwt as pyjwt

from sqlalchemy.exc import IntegrityError

from langflow.api.utils import DbSession, CurrentActiveUser
from langflow.services.auth.utils import (
    authenticate_user,
    create_refresh_token,
    create_user_longterm_token,
    create_user_tokens,
    get_user_by_username,
    verify_password,
    get_password_hash,
)
from langflow.services.database.models.sso_token import SSOToken, upsert_access_token
from langflow.services.auth import utils as auth_utils
from langflow.services.database.models.folder.utils import UUID, Folder, DEFAULT_FOLDER_DESCRIPTION, \
    DEFAULT_FOLDER_NAME, Flow, select, update, and_, create_default_folder_if_it_doesnt_exist
from langflow.services.deps import get_session, get_settings_service, get_variable_service, session_scope, get_db_service
from langflow.services.settings.service import SettingsService
from langflow.services.variable.service import VariableService
from loguru import logger
from langflow.services.variable.constants import CREDENTIAL_TYPE

router = APIRouter(tags=["SSO"])


@router.get("/sso/check_feishu_token", response_class=JSONResponse)
async def check_feishu_token(
    current_user: CurrentActiveUser,
    db: DbSession,
) -> dict:
    """检查当前用户是否存储了有效的飞书OAuth token"""
    try:
        from datetime import datetime, timezone
        
        sso_token = (await db.exec(select(SSOToken).where(SSOToken.user_id == current_user.id))).first()
        
        # 检查记录是否存在
        if not sso_token:
            logger.info(f"User {current_user.id} has no SSO token record")
            return {"has_token": False}
        
        # 检查 access_token 和 refresh_token 是否存在且不为空
        if not sso_token.access_token or not sso_token.refresh_token:
            logger.info(f"User {current_user.id} has incomplete token data")
            return {"has_token": False}
        
        # 检查 token 是否过期
        if sso_token.expires_at:
            now = datetime.now(timezone.utc)
            # 如果 expires_at 没有时区信息，假设它是 UTC
            expires_at = sso_token.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            
            if now >= expires_at:
                logger.info(f"User {current_user.id} token has expired at {expires_at}")
                return {"has_token": False}
        
        logger.info(f"User {current_user.id} has valid SSO token")
        return {"has_token": True}
        
    except Exception as e:
        logger.error(f"Error checking feishu token: {traceback.format_exc()}")
        return {"has_token": False}


async def get_user_from_session(request: Request):
    user = request.session.get("casdoorUser")
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user


def get_api_key_from_username(username: str):
    # response = requests.get(f'https://g4.dhgateinternal.com/box/get_codellama_user_config_by_username_for_plugin/{username}/').json()
    # return response['models'][0]['apiKey']
    api_url = f"https://www.dhcoder.net/api/user/{username}@dhgate.com/llm-api-key/"
    response = requests.get(api_url, headers={"X-API-Token": "FABRA9fhSYQG715geYSinDx4"}, timeout=10)
    data = response.json()
    llm_api_key = data["llm_api_key"]
    return llm_api_key


async def update_dhgate_llm_api_key(userid: str, username: str, db: DbSession, variable_service: VariableService):
    global_variable_name = 'dhgate-llm-api-key'
    try:
        try:
            async with session_scope() as session:
                dhgate_llm_api_key = await variable_service.get_variable(field='', name=global_variable_name, session=session, user_id=userid)
            logger.info(f'dhgate_llm_api_key alreay exists: {dhgate_llm_api_key}')
        except ValueError as e:
            logger.info(f'dhgate_llm_api_key not exists, create it for user: {username}')
            dhgate_llm_api_key = get_api_key_from_username(username)
            await variable_service.create_variable(
                user_id=userid,
                name=global_variable_name,
                value=dhgate_llm_api_key,
                default_fields=[],
                type_=CREDENTIAL_TYPE,
                session=db,
            )
        return True
    except Exception as e:
        logger.exception(str(e))
        return None


async def create_dhgate_default_folder_if_it_doesnt_exist(session: DbSession, user_id: UUID):
    folder = (await session.exec(
        select(Folder).where(and_(Folder.user_id == user_id, Folder.name == DEFAULT_FOLDER_NAME)))).first()
    if not folder:
        folder = Folder(
            name=DEFAULT_FOLDER_NAME,
            user_id=user_id,
            description=DEFAULT_FOLDER_DESCRIPTION,
        )
        session.add(folder)
        await session.commit()
        await session.refresh(folder)
        await session.exec(
            update(Flow)
            .where(
                and_(
                    Flow.folder_id is None,
                    Flow.user_id == user_id,
                )
            )
            .values(folder_id=folder.id)
        )
        await session.commit()
    return folder


async def get_user_from_db(username: str, password: str, db: DbSession, variable_service: VariableService):
    user = await get_user_by_username(db, username)

    if not user:
        # 如果用户不存在，新建用户
        from langflow.services.database.models.user import User, UserCreate
        user = UserCreate(username=username, password=password)
        new_user = User.model_validate(user, from_attributes=True)
        try:
            new_user.password = get_password_hash(user.password)
            new_user.is_active = True
            if username == "lidongming":
                new_user.is_superuser = True
            db.add(new_user)
            await db.commit()
            await db.refresh(new_user)
            folder = await create_default_folder_if_it_doesnt_exist(db, new_user.id)
            if not folder:
                raise HTTPException(status_code=500, detail="Error creating default folder")
        except IntegrityError as e:
            await db.rollback()
            raise HTTPException(status_code=400, detail="This username is unavailable.") from e
        user = await get_user_by_username(db, username)

    if not user.is_active:
        if not user.last_login_at:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Waiting for approval")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive user")

    if not await update_dhgate_llm_api_key(userid=user.id, username=user.username, db=db, variable_service=variable_service):
        raise HTTPException(status_code=500, detail='update DHGate LLM key error')

    return user


async def handle_successful_authentication(user, response: Response, db: DbSession,
                                           settings_service: SettingsService, variable_service: VariableService):
    auth_settings = settings_service.auth_settings
    tokens = await create_user_tokens(user_id=user.id, db=db, update_last_login=True)
    response.set_cookie(
        "refresh_token_lf",
        tokens["refresh_token"],
        httponly=auth_settings.REFRESH_HTTPONLY,
        samesite=auth_settings.REFRESH_SAME_SITE,
        secure=auth_settings.REFRESH_SECURE,
        expires=auth_settings.REFRESH_TOKEN_EXPIRE_SECONDS,
        domain=auth_settings.COOKIE_DOMAIN,
    )
    response.set_cookie(
        "access_token_lf",
        tokens["access_token"],
        httponly=auth_settings.ACCESS_HTTPONLY,
        samesite=auth_settings.ACCESS_SAME_SITE,
        secure=auth_settings.ACCESS_SECURE,
        expires=auth_settings.ACCESS_TOKEN_EXPIRE_SECONDS,
        domain=auth_settings.COOKIE_DOMAIN,
    )
    response.set_cookie(
        "apikey_tkn_lflw",
        str(user.store_api_key),
        httponly=auth_settings.ACCESS_HTTPONLY,
        samesite=auth_settings.ACCESS_SAME_SITE,
        secure=auth_settings.ACCESS_SECURE,
        expires=None,  # Set to None to make it a session cookie
        domain=auth_settings.COOKIE_DOMAIN,
    )
    await variable_service.initialize_user_variables(user.id, db)
    # Create default folder for user if it doesn't exist
    await create_dhgate_default_folder_if_it_doesnt_exist(db, user.id)
    return {"status": "ok", "data": tokens}


@router.post("/auth/cas/login", response_class=JSONResponse)
async def login_via_cas(response: Response,
                        request: Request,
                        db: DbSession,
                        settings_service: SettingsService = Depends(get_settings_service),
                        variable_service: VariableService = Depends(get_variable_service)):
    ticket = request.query_params.get("ticket")
    service_url = request.query_params.get("service_url")

    cas_client = CASClient(
        version=3,
        service_url=service_url,
        # server_url='https://sso.eos.dhgate.com/cas',
        # server_url='http://127.0.0.1:8000/cas/dhgate/application_python_example',
        server_url='http://172.21.80.24/cas',
    )

    user, attributes, pgtiou = cas_client.verify_ticket(ticket)
    if not user:
        return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                             detail='Failed to verify ticket.')

    try:
        user = await get_user_from_db(user, str(uuid.uuid4()), db, variable_service)
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise exc
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    if user:
        return await handle_successful_authentication(user, response, db, settings_service, variable_service)
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def refresh_expired_token(settings_service: SettingsService):
    from datetime import datetime, timedelta
    token_url = "https://open.feishu.cn/open-apis/authen/v2/oauth/token"

    async with get_db_service().with_session() as db:
        stmt = select(SSOToken)
        result = await db.exec(stmt)
        tokens = result.all()

        for token in tokens:
            try:
                # refresh_token = await get_refresh_token(db, settings_service, token.user_id)
                refresh_token = auth_utils.decrypt_api_key(token.refresh_token, settings_service=settings_service)
                data = {
                    'grant_type': 'refresh_token',
                    'refresh_token': refresh_token,
                    'client_id': 'cli_a7e8e191a061100c',
                    'client_secret': 'H40xgX0ZiL62vU90rg2UycEtrMZM6XPH',
                }
                headers = {"Content-Type": "application/x-www-form-urlencoded"}
                response = requests.post(token_url, data=data, headers=headers)

                if response.status_code == 200:
                    new_token_data = response.json()
                    await upsert_access_token(db, settings_service, token.user_id, new_token_data['access_token'],
                                              new_token_data['refresh_token'], new_token_data['expires_in'])
                else:
                    logger.error(f"refresh_token response error: {response.text}")
                    await db.delete(token)
                    await db.commit()
            except Exception as e:
                logger.error(f'refresh_expired_token error: {traceback.format_exc()}')


@router.post("/auth/oauth2/login", response_class=JSONResponse)
async def login_via_oauth2(response: Response,
                           request: Request,
                           db: DbSession,
                           settings_service: SettingsService = Depends(get_settings_service),
                           variable_service: VariableService = Depends(get_variable_service)):
    # 获取授权后的token
    token_url = "https://open.feishu.cn/open-apis/authen/v2/oauth/token"
    code = request.query_params.get("ticket")
    service_url = request.query_params.get("service_url")
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": 'cli_a7e8e191a061100c',
        "client_secret": 'H40xgX0ZiL62vU90rg2UycEtrMZM6XPH',
        "redirect_uri": service_url,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    token = requests.post(token_url, data=data, headers=headers)
    token = token.json()
    if not token.get('access_token', None):
        raise HTTPException(status_code=400, detail="Failed to obtain token")

    # 使用token获取用户信息
    headers = {'Authorization': f'Bearer {token["access_token"]}'}
    user_info = requests.get('https://open.feishu.cn/open-apis/authen/v1/user_info', headers=headers)
    user_info = user_info.json()['data']
    email = user_info.get('email', None)
    user = email.split("@")[0]

    if not user:
        return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                             detail='Failed to verify ticket.')

    try:
        user = await get_user_from_db(user, str(uuid.uuid4()), db, variable_service)
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise exc
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    if user:
        await upsert_access_token(db, settings_service, user.id, token['access_token'], token['refresh_token'], token['expires_in'])
        response.set_cookie(
            "feishu_oauth2",
            'true'
        )
        return await handle_successful_authentication(user, response, db, settings_service, variable_service)
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/auth/jwt/login", response_class=JSONResponse)
async def login_via_jwt(response: Response,
                        request: Request,
                        db: DbSession,
                        settings_service: SettingsService = Depends(get_settings_service),
                        variable_service: VariableService = Depends(get_variable_service)):
    """
    External JWT token login for iframe embedding.
    Expects a JWT token in the request body with username field.
    """
    try:
        # 从请求体中获取JWT token
        body = await request.json()
        token = body.get("auth_token")
        
        if not token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="auth_token is required in request body"
            )
        
        # 获取公钥
        public_key = b"-----BEGIN PUBLIC KEY-----MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAm/RuJN0mq45tW3vtF68/2J+InNi1J3/B+p59uW0TbqPx5CMCveF7vTdwEympMTPC56/lR2sbPV8b3w5l4kFjYa+Nfyr2dL4fuNMkVOW87A9r+DrcMeiJR9qnKPnwjyOXyXEGLiafL7IcwYHSe2cGiRouzRAqPVnW/dXnhkAoc9zhfOJz6abL60H4dxhoQWr8yYr6q4lEk/GFbf2NRgMDGhRVZWgW+E86DZ7iHl62sBRVb7xayWv5mhCy1+FNX83M4ykJ8VqSZvjfBmATPB5YisTKSqiNsJluzfkpwTBGPdQpp6LwVB3HR1geuMsQwfairXiSwwHfj0IBEVX8RJJ1gQIDAQAB-----END PUBLIC KEY-----"

        # 解码JWT token
        try:
            payload = pyjwt.decode(
                token, 
                public_key,
                algorithms=['RS256']
            )
        except pyjwt.InvalidTokenError as e:
            logger.error(f"Invalid JWT token: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid JWT token"
            )
        
        # 从payload中获取username
        username = payload.get('username')
        if not username:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="username not found in JWT token"
            )
        
        # 获取或创建用户
        try:
            user = await get_user_from_db(username, str(uuid.uuid4()), db, variable_service)
        except Exception as exc:
            if isinstance(exc, HTTPException):
                raise exc
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(exc),
            ) from exc
        
        if user:
            return await handle_successful_authentication(user, response, db, settings_service, variable_service)
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Failed to authenticate user",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"JWT login error: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Authentication error: {str(e)}"
        )
