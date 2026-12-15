"""add generation events and lifecycle fields
Revision ID: f7faf4c97a6a
Revises: 91978f889faf
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f7faf4c97a6a"
down_revision: str | Sequence[str] | None = "91978f889faf"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""

    # Persisted events for streaming and reconnection.
    op.create_table(
        "generation_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("generation_id", sa.Uuid(), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "sequence_number > 0",
            name="ck_generation_events_valid_sequence_number",
        ),
        sa.ForeignKeyConstraint(
            ["generation_id"],
            ["generations.id"],
            ondelete="CASCADE",
            name="fk_generation_events_generation_id_generations",
        ),
        sa.PrimaryKeyConstraint(
            "id",
            name="pk_generation_events",
        ),
        sa.UniqueConstraint(
            "generation_id",
            "sequence_number",
            name="uq_generation_events_sequence",
        ),
    )

    op.create_index(
        "ix_generation_events_generation_created",
        "generation_events",
        ["generation_id", "created_at"],
    )

    # Additional generation lifecycle fields.
    op.add_column(
        "generations",
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "generations",
        sa.Column("input_tokens", sa.Integer(), nullable=True),
    )
    op.add_column(
        "generations",
        sa.Column("output_tokens", sa.Integer(), nullable=True),
    )
    op.add_column(
        "generations",
        sa.Column("finish_reason", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "generations",
        sa.Column(
            "first_token_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "generations",
        sa.Column(
            "cancel_requested_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    # Only one queued/running generation per conversation.
    op.create_index(
        "uq_generations_active_conversation",
        "generations",
        ["conversation_id"],
        unique=True,
        sqlite_where=sa.text("status IN ('queued', 'running')"),
        postgresql_where=sa.text("status IN ('queued', 'running')"),
    )

    # Nullable idempotency keys allow requests without a supplied key.
    op.create_index(
        "uq_generations_user_idempotency",
        "generations",
        ["user_id", "idempotency_key"],
        unique=True,
    )

    # Update the message status constraint.
    with op.batch_alter_table("messages") as batch_op:
        batch_op.drop_constraint(
            op.f("ck_messages_valid_status"),
            type_="check",
        )
        batch_op.create_check_constraint(
            "valid_status",
            "status IN ('pending', 'completed', 'failed', 'superseded')",
        )


def downgrade() -> None:
    """Downgrade schema."""

    with op.batch_alter_table("messages") as batch_op:
        batch_op.drop_constraint(
            op.f("ck_messages_valid_status"),
            type_="check",
        )
        batch_op.create_check_constraint(
            "valid_status",
            "status IN ('completed', 'failed')",
        )

    op.drop_index(
        "uq_generations_user_idempotency",
        table_name="generations",
    )

    op.drop_index(
        "uq_generations_active_conversation",
        table_name="generations",
    )

    op.drop_column("generations", "cancel_requested_at")
    op.drop_column("generations", "first_token_at")
    op.drop_column("generations", "finish_reason")
    op.drop_column("generations", "output_tokens")
    op.drop_column("generations", "input_tokens")
    op.drop_column("generations", "idempotency_key")

    op.drop_index(
        "ix_generation_events_generation_created",
        table_name="generation_events",
    )
    op.drop_table("generation_events")
