"""lab issuance fields on documents and patient_profiles.abha_hash

Revision ID: 0014
Revises: 0013
Create Date: 2026-11-28 18:50:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("patient_profiles", schema=None) as batch_op:
        batch_op.add_column(sa.Column("abha_hash", sa.String(length=64), nullable=True))
        batch_op.create_index(batch_op.f("ix_patient_profiles_abha_hash"), ["abha_hash"], unique=False)

    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.add_column(sa.Column("issuer_address", sa.String(length=42), nullable=True))
        batch_op.add_column(sa.Column("issued_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("lab_signature", sa.String(length=134), nullable=True))
        batch_op.add_column(sa.Column("issuer_verified", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("matched_issuance_id", sa.Uuid(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.drop_column("matched_issuance_id")
        batch_op.drop_column("issuer_verified")
        batch_op.drop_column("lab_signature")
        batch_op.drop_column("issued_at")
        batch_op.drop_column("issuer_address")

    with op.batch_alter_table("patient_profiles", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_patient_profiles_abha_hash"))
        batch_op.drop_column("abha_hash")
