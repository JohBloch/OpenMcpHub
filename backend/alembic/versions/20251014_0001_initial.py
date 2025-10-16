"""initial schema baseline

Revision ID: 20251014_0001
Revises: 
Create Date: 2025-10-14
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251014_0001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # This assumes tables already created by SQLModel metadata for baseline.
    pass

def downgrade():
    pass
