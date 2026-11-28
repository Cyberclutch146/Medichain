"""phone_otp_challenges

Revision ID: 0018
Revises: 0017
Create Date: 2026-11-28 20:25:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "phone_otp_challenges",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("phone", sa.String(length=24), nullable=False),
        sa.Column("otp_hash", sa.String(length=64), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("phone_otp_challenges", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_phone_otp_challenges_phone"), ["phone"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("phone_otp_challenges", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_phone_otp_challenges_phone"))
    op.drop_table("phone_otp_challenges")
