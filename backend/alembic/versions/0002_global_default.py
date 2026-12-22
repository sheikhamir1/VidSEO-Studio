"""Add the persisted global model default provider to app_settings.

Revision ID: 0002_global_default
Revises: 0001_initial
Create Date: 2026-12-22
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_global_default"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "app_settings",
        sa.Column("default_provider", sa.String(length=40), nullable=False, server_default="gemini"),
    )


def downgrade() -> None:
    op.drop_column("app_settings", "default_provider")
