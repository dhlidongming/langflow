"""remove ssotoken index

Revision ID: 3312debcd043
Revises: aba0a4e3efe9
Create Date: 2025-01-14 10:14:24.870955

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel
from sqlalchemy.engine.reflection import Inspector
from langflow.utils import migration
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision: str = '3312debcd043'
down_revision: Union[str, None] = 'aba0a4e3efe9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)  # type: ignore
    existing_tables = inspector.get_table_names()

    if "ssotoken" in existing_tables:
        ssotoken_constraints = inspector.get_unique_constraints("ssotoken")
        try:
            for constraint in ssotoken_constraints:
                if "access_token" in constraint['column_names']:
                    with op.batch_alter_table("ssotoken", schema=None) as batch_op:
                        batch_op.drop_constraint(constraint['name'], type_="unique")
                if "refresh_token" in constraint['column_names']:
                    with op.batch_alter_table("ssotoken", schema=None) as batch_op:
                        batch_op.drop_constraint(constraint['name'], type_="unique")
        except Exception as e:
            print(e)
            pass

    if "ssotoken" in existing_tables:
        # 获取表中的现有索引信息
        indexes = inspector.get_indexes('ssotoken')
        with op.batch_alter_table('ssotoken', schema=None) as batch_op:
            # 根据当前的索引名来安全地移除索引
            for index in indexes:
                if 'refresh_token' in index['column_names']:
                    batch_op.drop_index(index['name'])
                if 'access_token' in index['column_names']:
                    batch_op.drop_index(index['name'])


def downgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)  # type: ignore
    existing_tables = inspector.get_table_names()

    if "ssotoken" in existing_tables:
        with op.batch_alter_table('ssotoken', schema=None) as batch_op:
            batch_op.create_index('ix_ssotoken_access_token', ['access_token'], unique=True)
            batch_op.create_index('ix_ssotoken_refresh_token', ['refresh_token'], unique=True)

    if "ssotoken" in existing_tables:
        ssotoken_constraints = inspector.get_unique_constraints("ssotoken")
        try:
            # 还原对 ssotoken 表删除的唯一约束
            unique_constraints_names = [constraint['name'] for constraint in ssotoken_constraints]
            if "ssotoken_access_token_key" not in unique_constraints_names:
                with op.batch_alter_table("ssotoken", schema=None) as batch_op:
                    batch_op.create_unique_constraint('ssotoken_access_token_key', ['access_token'])

            if "ssotoken_refresh_token_key" not in unique_constraints_names:
                with op.batch_alter_table("ssotoken", schema=None) as batch_op:
                    batch_op.create_unique_constraint('ssotoken_refresh_token_key', ['refresh_token'])

        except Exception as e:
            print(e)
            pass

