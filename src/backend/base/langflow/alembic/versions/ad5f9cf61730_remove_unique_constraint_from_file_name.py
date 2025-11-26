"""remove_unique_constraint_from_file_name

Revision ID: ad5f9cf61730
Revises: d9a6ea21edcd
Create Date: 2025-11-26 17:32:08.466263

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel
from sqlalchemy.engine.reflection import Inspector
from langflow.utils import migration


# revision identifiers, used by Alembic.
revision: str = 'ad5f9cf61730'
down_revision: Union[str, None] = 'd9a6ea21edcd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# TODO 上游工程也对unique字段做了更改，合并代码时需要妥善处理（保证alembic版本是线性的）

def upgrade() -> None:
    """删除 file 表中 name 字段的唯一约束"""
    conn = op.get_bind()
    inspector = sa.inspect(conn)  # type: ignore

    try:
        # 检查 file 表是否存在
        tables = inspector.get_table_names()
        if "file" not in tables:
            return

        # 获取 file 表的唯一约束
        file_constraints = inspector.get_unique_constraints("file")

        # 查找 name 字段的唯一约束
        constraint_to_drop = None
        for constraint in file_constraints:
            if "name" in constraint.get("column_names", []):
                constraint_to_drop = constraint.get("name")
                break

        # 如果找到约束，则删除
        if constraint_to_drop:
            with op.batch_alter_table("file", schema=None) as batch_op:
                batch_op.drop_constraint(constraint_to_drop, type_="unique")
    except Exception as e:
        print(f"Error during upgrade: {e}")
        pass


def downgrade() -> None:
    """恢复 file 表中 name 字段的唯一约束"""
    conn = op.get_bind()
    inspector = sa.inspect(conn)  # type: ignore

    try:
        # 检查 file 表是否存在
        tables = inspector.get_table_names()
        if "file" not in tables:
            return

        # 获取 file 表的唯一约束
        file_constraints = inspector.get_unique_constraints("file")

        # 检查 name 字段是否已经有唯一约束
        has_name_constraint = any(
            "name" in constraint.get("column_names", [])
            for constraint in file_constraints
        )

        # 如果没有约束，则创建
        if not has_name_constraint:
            with op.batch_alter_table("file", schema=None) as batch_op:
                batch_op.create_unique_constraint("uq_file_name", ["name"])
    except Exception as e:
        print(f"Error during downgrade: {e}")
        pass