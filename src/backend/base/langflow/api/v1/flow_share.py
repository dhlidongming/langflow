from uuid import UUID
from typing import List, Annotated

from fastapi import APIRouter, Depends, HTTPException

from langflow.api.utils import CurrentActiveUser, DbSession
from langflow.helpers.flow import get_flow_by_id_or_endpoint_name
from langflow.services.auth import utils as auth_utils

from langflow.services.database.models.flow import Flow
from langflow.services.database.models.flow_share.model import FlowShareRequest, FlowShareCreate, FlowShareResponse, \
    FlowSharesResponse, FlowShare
from langflow.services.database.models.flow_share.crud import (
    create_flow_share,
    get_flow_shares_by_flow_id,
    get_share_by_id,
    delete_flow_share,
)

router = APIRouter(tags=["FlowShare"], prefix="/flow_share")


@router.get("/flow/{flow_id_or_name}", response_model=FlowSharesResponse)
async def get_flow_shares(
    flow: Annotated[Flow, Depends(get_flow_by_id_or_endpoint_name)],
    current_user: CurrentActiveUser,
    db: DbSession,
) -> FlowSharesResponse:
    """
    获取工作流的所有分享记录
    """
    try:
        # 检查当前用户是否有权限查看此工作流的分享记录
        if not flow:
            raise HTTPException(status_code=404, detail="工作流不存在")

        if flow.user_id != current_user.id and not current_user.is_superuser:
            raise HTTPException(status_code=403, detail="没有权限查看此工作流的分享记录")

        shares = await get_flow_shares_by_flow_id(db, flow)
        return FlowSharesResponse(shares=shares)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{flow_id_or_name}", response_model=FlowShareResponse)
async def share_flow_with_user(
    share_request: FlowShareRequest,
    current_user: CurrentActiveUser,
    flow: Annotated[Flow, Depends(get_flow_by_id_or_endpoint_name)],
    db: DbSession,
) -> FlowShareResponse:
    """
    分享工作流给指定用户
    """
    try:
        # 检查当前用户是否有权限分享此工作流
        if not flow:
            raise HTTPException(status_code=404, detail="工作流不存在")

        if flow.user_id != current_user.id and not current_user.is_superuser:
            raise HTTPException(status_code=403, detail="没有权限分享此工作流")

        # 创建分享记录
        flow_share_create = FlowShareCreate(
            flow_id=flow.id,
            user_id=share_request.user_id,
            permission=share_request.permission
        )

        flow_share = await create_flow_share(db, flow_share_create)
        return flow_share
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{share_id}")
async def remove_flow_share(
    flow_share: Annotated[FlowShare, Depends(get_share_by_id)],
    current_user: CurrentActiveUser,
    db: DbSession,
):
    """
    删除工作流分享记录
    """
    try:
        flow = await get_flow_by_id_or_endpoint_name(str(flow_share.flow_id))
        if not flow:
            raise HTTPException(status_code=404, detail="工作流不存在")

        if flow.user_id != current_user.id and not current_user.is_superuser:
            raise HTTPException(status_code=403, detail="没有权限删除此工作流的分享记录")

        await delete_flow_share(db, flow_share.id)
        return {"detail": "工作流分享记录已删除"}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
