"""Merge branches

Revision ID: 8c3dce2c9a25
Revises: 1eab2c3eb45e, 48a25318da75
Create Date: 2024-11-13 18:45:16.180369

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel
from sqlalchemy.engine.reflection import Inspector
from langflow.utils import migration


# revision identifiers, used by Alembic.
revision: str = '8c3dce2c9a25'
down_revision: Union[str, None] = ('1eab2c3eb45e', '48a25318da75')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    pass


def downgrade() -> None:
    conn = op.get_bind()
    pass
