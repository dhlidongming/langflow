from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, Enum, ForeignKey, String
from sqlmodel import Field, Relationship, SQLModel

from langflow.services.database.models.flow_share.schema import FlowSharePermission

if TYPE_CHECKING:
    from langflow.services.database.models.flow import Flow
    from langflow.services.database.models.user import User


class FlowShareBase(SQLModel):
    """Flow share base model."""

    flow_id: UUID = Field(index=True)
    user_id: UUID = Field(index=True)
    permission: FlowSharePermission = Field()


class FlowShare(FlowShareBase, table=True):  # type: ignore[call-arg]
    """Flow share model."""

    __tablename__ = "flow_share"

    id: UUID = Field(default_factory=uuid4, primary_key=True, unique=True)
    flow_id: UUID = Field(foreign_key="flow.id", nullable=False, index=True)
    user_id: UUID = Field(foreign_key="user.id", nullable=False, index=True)
    permission: FlowSharePermission = Field(sa_column=Column(Enum(FlowSharePermission), nullable=False))
    updated_at: datetime | None = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=True)

    # 关系
    flow: "Flow" = Relationship(back_populates="shares")
    user: "User" = Relationship(back_populates="shared_flows")


class FlowShareCreate(FlowShareBase):
    """Flow share create model."""

    pass


class FlowShareRead(FlowShareBase):
    """Flow share read model."""

    id: UUID
    updated_at: datetime


class FlowShareRequest(SQLModel):
    """Flow share request schema."""

    user_id: UUID
    permission: FlowSharePermission


class FlowShareResponse(SQLModel):
    """Flow share response schema."""

    id: UUID
    flow_id: UUID
    user_id: UUID
    permission: FlowSharePermission
    updated_at: datetime


class FlowSharesResponse(SQLModel):
    """Flow shares response schema."""

    shares: list[FlowShareResponse]
