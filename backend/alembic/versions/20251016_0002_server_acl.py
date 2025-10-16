"""add allowed_group_ids to mcp_servers

Revision ID: 20251016_0002
Revises: 20251014_0001
Create Date: 2025-10-16
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20251016_0002'
down_revision = '20251014_0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('mcp_servers') as batch_op:
        batch_op.add_column(sa.Column('allowed_group_ids', sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('mcp_servers') as batch_op:
        batch_op.drop_column('allowed_group_ids')
