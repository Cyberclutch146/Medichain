"""One live account per phone: normalise users.phone and make it unique among live users.

Revision ID: 0019
Revises: 0018
Create Date: 2026-11-29 12:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Phones were self-entered before 0019: keep only digits and "+", the form every lookup uses.
    users = sa.table("users", sa.column("id", sa.Uuid()), sa.column("phone", sa.String()))
    conn = op.get_bind()
    for uid, phone in conn.execute(sa.select(users.c.id, users.c.phone).where(users.c.phone.is_not(None))).all():
        clean = "".join(ch for ch in phone.strip() if ch.isdigit() or ch == "+")
        if clean != phone:
            conn.execute(users.update().where(users.c.id == uid).values(phone=clean or None))
    # Fails if two live accounts share a phone: that is exactly the state this closes; resolve by hand.
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.create_index(
            "uq_users_phone_live",
            ["phone"],
            unique=True,
            sqlite_where=sa.text("deleted_at IS NULL"),
            postgresql_where=sa.text("deleted_at IS NULL"),
        )


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index("uq_users_phone_live")
