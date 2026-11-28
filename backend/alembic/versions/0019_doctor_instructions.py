"""doctor_instructions

Revision ID: 0019
Revises: 0018
Create Date: 2026-11-29 02:50:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "doctor_instructions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("patient_id", sa.Uuid(), nullable=False),
        sa.Column("doctor_id", sa.Uuid(), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("audio_storage_key", sa.String(length=200), nullable=True),
        sa.Column("audio_content_type", sa.String(length=64), nullable=True),
        sa.Column("audio_enc_dek", sa.LargeBinary(), nullable=True),
        sa.Column("audio_iv", sa.LargeBinary(), nullable=True),
        sa.Column("audio_duration_sec", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["doctor_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["patient_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("doctor_instructions", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_doctor_instructions_doctor_id"), ["doctor_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_doctor_instructions_patient_id"), ["patient_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("doctor_instructions", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_doctor_instructions_patient_id"))
        batch_op.drop_index(batch_op.f("ix_doctor_instructions_doctor_id"))
    op.drop_table("doctor_instructions")
