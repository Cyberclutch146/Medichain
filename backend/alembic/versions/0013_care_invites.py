"""care_relationships invites (nullable caregiver_id, caregiver_phone, accepted_at)

Revision ID: 0013
Revises: 0012
Create Date: 2026-11-28 16:40:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("care_relationships", schema=None) as batch_op:
        batch_op.alter_column("caregiver_id", existing_type=sa.Uuid(), nullable=True)
        batch_op.add_column(sa.Column("caregiver_phone", sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index(batch_op.f("ix_care_relationships_caregiver_phone"), ["caregiver_phone"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("care_relationships", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_care_relationships_caregiver_phone"))
        batch_op.drop_column("accepted_at")
        batch_op.drop_column("caregiver_phone")
        batch_op.alter_column("caregiver_id", existing_type=sa.Uuid(), nullable=False)
