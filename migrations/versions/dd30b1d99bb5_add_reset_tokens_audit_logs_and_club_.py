"""Add reset tokens audit logs and club images

Revision ID: dd30b1d99bb5
Revises: 
Create Date: 2026-12-16 23:53:33.781905

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'dd30b1d99bb5'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    user_columns = {column["name"] for column in inspector.get_columns("users")}

    if "avatar_path" in user_columns:
        with op.batch_alter_table("users", schema=None) as batch_op:
            batch_op.drop_column("avatar_path")

    if "password_reset_tokens" not in inspector.get_table_names():
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.UniqueConstraint("token_hash"),
        )
        op.create_index(
            "ix_password_reset_tokens_token_hash",
            "password_reset_tokens",
            ["token_hash"],
            unique=True,
        )

    if "audit_logs" not in inspector.get_table_names():
        op.create_table(
            "audit_logs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("actor_id", sa.Integer(), nullable=True),
            sa.Column("action", sa.String(length=80), nullable=False),
            sa.Column("target_type", sa.String(length=80), nullable=False),
            sa.Column("target_id", sa.Integer(), nullable=True),
            sa.Column("detail", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["actor_id"], ["users.id"]),
        )

    inspector = sa.inspect(bind)
    club_columns = {column["name"] for column in inspector.get_columns("clubs")}
    club_additions = [
        ("president_name", sa.String(length=120)),
        ("vice_president_name", sa.String(length=120)),
        ("board_members", sa.JSON()),
        ("logo_path", sa.String(length=255)),
        ("banner_path", sa.String(length=255)),
    ]
    missing = [(name, column) for name, column in club_additions if name not in club_columns]
    if missing:
        with op.batch_alter_table("clubs", schema=None) as batch_op:
            for name, column in missing:
                kwargs = {}
                if name == "board_members":
                    kwargs["nullable"] = False
                    kwargs["server_default"] = sa.text("'[]'")
                batch_op.add_column(sa.Column(name, column.type, **kwargs))

    # ### end Alembic commands ###


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "audit_logs" in inspector.get_table_names():
        op.drop_table("audit_logs")
    if "password_reset_tokens" in inspector.get_table_names():
        op.drop_index(
            "ix_password_reset_tokens_token_hash",
            table_name="password_reset_tokens",
        )
        op.drop_table("password_reset_tokens")

    club_columns = {column["name"] for column in inspector.get_columns("clubs")}
    club_removals = [
        name for name in (
            "president_name",
            "vice_president_name",
            "board_members",
            "logo_path",
            "banner_path",
        ) if name in club_columns
    ]
    if club_removals:
        with op.batch_alter_table("clubs", schema=None) as batch_op:
            for name in club_removals:
                batch_op.drop_column(name)

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('avatar_path', sa.VARCHAR(length=255), nullable=True))

    # ### end Alembic commands ###
