from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from langflow.services.database.models.user import User


class SSOToken(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True, unique=True)
    user_id: UUID = Field(index=True, foreign_key="user.id", nullable=True)
    user: "User" = Relationship(back_populates="sso_token")
    access_token: str = Field(unique=True)
    refresh_token: str = Field(unique=True)
    expires_at: datetime | None = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=True)
