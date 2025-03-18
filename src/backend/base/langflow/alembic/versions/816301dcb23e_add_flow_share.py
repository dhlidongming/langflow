"""add flow share

Revision ID: 816301dcb23e
Revises: 51b0f5edecc3
Create Date: 2025-03-17 00:13:30.139638

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel
from sqlalchemy.engine.reflection import Inspector
from langflow.utils import migration


# revision identifiers, used by Alembic.
revision: str = '816301dcb23e'
down_revision: Union[str, None] = '51b0f5edecc3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)
    tables = inspector.get_table_names()
    
    # 检查枚举类型是否已存在
    if conn.dialect.name == 'postgresql':
        result = conn.execute(sa.text(
            "SELECT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'flowsharepermission')"
        ))
        enum_exists = result.scalar()
        if enum_exists:
            op.execute("DROP TYPE IF EXISTS flowsharepermission")
    
    if 'flow_share' not in tables:
        op.create_table('flow_share',
            sa.Column('flow_id', sqlmodel.sql.sqltypes.types.Uuid(), nullable=False, index=True),
            sa.Column('user_id', sqlmodel.sql.sqltypes.types.Uuid(), nullable=False, index=True),
            sa.Column('permission', sa.Enum('READ', 'EDIT', name='flowsharepermission'), nullable=False),
            sa.Column('id', sqlmodel.sql.sqltypes.types.Uuid(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['flow_id'], ['flow.id'], ),
            sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
            sa.PrimaryKeyConstraint('id')
        )

    indexes = inspector.get_indexes('flow_share')
    index_names = [index['name'] for index in indexes]
    with op.batch_alter_table('flow_share', schema=None) as batch_op:
        # 根据当前的索引名来安全地移除索引
        if 'ix_flow_share_user_id' in index_names:
            batch_op.drop_index('ix_flow_share_user_id')
        if 'ix_flow_share_flow_id' in index_names:
            batch_op.drop_index('ix_flow_share_flow_id')
        batch_op.create_index('ix_flow_share_user_id', ['user_id'], unique=False)
        batch_op.create_index('ix_flow_share_flow_id', ['flow_id'], unique=False)
    # ### end Alembic commands ###


def downgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)
    tables = inspector.get_table_names()

    if 'flow_share' in tables:
        indexes = inspector.get_indexes('flow_share')
        index_names = [index['name'] for index in indexes]
        with op.batch_alter_table('flow_share', schema=None) as batch_op:
            if 'ix_flow_share_flow_id' in index_names:
                batch_op.drop_index('ix_flow_share_flow_id')
            if 'ix_flow_share_user_id' in index_names:
                batch_op.drop_index('ix_flow_share_user_id')
        op.drop_table('flow_share')
        
    if conn.dialect.name == 'postgresql':
        result = conn.execute(sa.text(
            "SELECT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'flowsharepermission')"
        ))
        enum_exists = result.scalar()
        if enum_exists:
            op.execute("DROP TYPE IF EXISTS flowsharepermission")
    # ### end Alembic commands ###

if __name__ == '__main__':
    upgrade()