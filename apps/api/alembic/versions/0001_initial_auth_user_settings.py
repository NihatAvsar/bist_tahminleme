"""initial auth and user settings placeholder

Revision ID: 0001_initial_auth_user_settings
Revises:
Create Date: 2026-07-09
"""

revision = "0001_initial_auth_user_settings"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # MVP uses SQLAlchemy Base.metadata.create_all in bootstrap.
    # Production teams should replace this placeholder with generated DDL.
    pass


def downgrade() -> None:
    pass
