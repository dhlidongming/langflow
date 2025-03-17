from fastapi import HTTPException
from typing import List, Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from langflow.services.database.models.flow.model import Flow
from langflow.services.database.models.flow_share.model import (
    FlowShare,
    FlowShareCreate,
    FlowShareRead,
)
from langflow.services.database.models.flow_share.schema import FlowSharePermission
from langflow.services.deps import session_scope


async def get_shared_folder_ids_by_user_id(db: AsyncSession, user_id: UUID):
    shared_flows = await get_shared_flows_by_user_id(db, user_id)
    # 获取这些Flow所在的文件夹
    shared_folder_ids = set(flow.folder_id for flow in shared_flows if flow.folder_id is not None)
    return shared_folder_ids


async def get_shared_flows_by_user_id(db: AsyncSession, user_id: UUID):
    # 使用selectinload加载shares，并使用.and_()过滤只属于当前用户的shares
    shared_flows_stmt = (
        select(Flow)
        .join(FlowShare, Flow.id == FlowShare.flow_id)
        .where(FlowShare.user_id == user_id)
    )
    shared_flows = (await db.execute(shared_flows_stmt)).scalars().all()
    return shared_flows


async def get_shared_flow_by_flow_user_id(db: AsyncSession, flow_id: UUID, user_id: UUID):
    shared_flow_stmt = (
        select(FlowShare)
        .where(FlowShare.user_id == user_id)
        .where(FlowShare.flow_id == flow_id)
    )
    shared_flow = (await db.execute(shared_flow_stmt)).scalars().first()
    return shared_flow


async def get_share_by_id(share_id: UUID):
    async with session_scope() as session:
        share = await session.get(FlowShare, share_id)
        if share is None:
            raise HTTPException(status_code=404, detail=f"FlowShare identifier {share_id} not found")
        return FlowShareRead.model_validate(share, from_attributes=True)


async def create_flow_share(
    db: AsyncSession, flow_share: FlowShareCreate
) -> FlowShareRead:
    """创建工作流分享记录"""
    # 检查是否已存在相同的分享记录
    stmt = select(FlowShare).where(
        FlowShare.flow_id == flow_share.flow_id,
        FlowShare.user_id == flow_share.user_id,
    )
    result = await db.execute(stmt)
    existing_share = result.scalars().first()

    if existing_share:
        # 如果已存在，则更新权限
        existing_share.permission = flow_share.permission
        await db.commit()
        await db.refresh(existing_share)
        return FlowShareRead.model_validate(existing_share)
    else:
        # 如果不存在，则创建新记录
        db_flow_share = FlowShare(
            flow_id=flow_share.flow_id,
            user_id=flow_share.user_id,
            permission=flow_share.permission,
        )
        db.add(db_flow_share)
        await db.commit()
        await db.refresh(db_flow_share)
        return FlowShareRead.model_validate(db_flow_share)


async def get_flow_shares_by_flow_id(
    db: AsyncSession, flow: Flow
) -> List[FlowShareRead]:
    """获取工作流的所有分享记录"""
    stmt = select(FlowShare).where(FlowShare.flow_id == flow.id)
    result = await db.execute(stmt)
    flow_shares = result.scalars().all()
    return [FlowShareRead.model_validate(share) for share in flow_shares]


async def delete_flow_share(db: AsyncSession, share_id: UUID) -> bool:
    """删除工作流分享记录"""
    stmt = select(FlowShare).where(FlowShare.id == share_id)
    result = await db.execute(stmt)
    flow_share = result.scalars().first()
    
    if flow_share:
        await db.delete(flow_share)
        await db.commit()
        return True
    return False
