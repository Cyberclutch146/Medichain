"""consent grantee_phone and nullable grantee_id

Revision ID: 0012
Revises: 0011
Create Date: 2026-11-28 16:30:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("consents", schema=None) as batch_op:
        batch_op.alter_column("grantee_id", existing_type=sa.Uuid(), nullable=True)
        batch_op.add_column(sa.Column("grantee_phone", sa.String(length=20), nullable=True))
        batch_op.create_index(batch_op.f("ix_consents_grantee_phone"), ["grantee_phone"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("consents", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_consents_grantee_phone"))
        batch_op.drop_column("grantee_phone")
        batch_op.alter_column("grantee_id", existing_type=sa.Uuid(), nullable=False)
