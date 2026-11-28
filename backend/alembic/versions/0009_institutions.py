"""institutions and documents.issuer_inst_id

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-28 16:10:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "institutions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("accreditation", sa.String(length=120), nullable=True),
        sa.Column("signing_address", sa.String(length=42), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("institutions", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_institutions_signing_address"), ["signing_address"], unique=False)

    op.create_table(
        "institution_members",
        sa.Column("institution_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["institution_id"], ["institutions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("institution_id", "user_id"),
    )

    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.add_column(sa.Column("issuer_inst_id", sa.Uuid(), nullable=True))
        batch_op.create_index(batch_op.f("ix_documents_issuer_inst_id"), ["issuer_inst_id"], unique=False)
        batch_op.create_foreign_key("fk_documents_issuer_inst_id_institutions", "institutions", ["issuer_inst_id"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.drop_constraint("fk_documents_issuer_inst_id_institutions", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_documents_issuer_inst_id"))
        batch_op.drop_column("issuer_inst_id")

    op.drop_table("institution_members")
    with op.batch_alter_table("institutions", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_institutions_signing_address"))
    op.drop_table("institutions")
