"""backfill display_name from email

Revision ID: 40fbcc91d2de
Revises: 1586ffbcff99
Create Date: 2026-11-25 06:48:55.470858

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "40fbcc91d2de"
down_revision: str | Sequence[str] | None = "1586ffbcff99"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Backfill display_name from email in batches to avoid long locks."""
    # autocommit_block() commits each batch, so row locks are released between batches.
    with op.get_context().autocommit_block():
        conn = op.get_bind()
        batch_size = 10000
        while True:
            result = conn.execute(
                sa.text(
                    """
                    UPDATE users
                    SET display_name = COALESCE(full_name, split_part(email, '@', 1))
                    WHERE id IN (
                        SELECT id FROM users
                        WHERE display_name IS NULL
                        ORDER BY id
                        LIMIT :batch_size
                    )
                    """
                ).bindparams(batch_size=batch_size)
            )
            if result.rowcount == 0:
                break


def downgrade() -> None:
    """Nothing to undo: clearing display_name would also erase values the app wrote."""
