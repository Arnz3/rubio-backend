"""cascade delete albums en pictures

Revision ID: 11c8565b13ff
Revises: 827cf53c882d
Create Date: 2026-12-19 15:31:22.796242

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '11c8565b13ff'
down_revision: Union[str, Sequence[str], None] = '827cf53c882d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: albums/pictures worden mee verwijderd met hun event/album."""
    op.drop_constraint("albums_event_id_fkey", "albums", type_="foreignkey")
    op.create_foreign_key(
        "albums_event_id_fkey", "albums", "events", ["event_id"], ["id"], ondelete="CASCADE"
    )
    op.drop_constraint("pictures_album_id_fkey", "pictures", type_="foreignkey")
    op.create_foreign_key(
        "pictures_album_id_fkey", "pictures", "albums", ["album_id"], ["id"], ondelete="CASCADE"
    )


def downgrade() -> None:
    """Downgrade schema: terug naar foreign keys zonder ON DELETE CASCADE."""
    op.drop_constraint("pictures_album_id_fkey", "pictures", type_="foreignkey")
    op.create_foreign_key("pictures_album_id_fkey", "pictures", "albums", ["album_id"], ["id"])
    op.drop_constraint("albums_event_id_fkey", "albums", type_="foreignkey")
    op.create_foreign_key("albums_event_id_fkey", "albums", "events", ["event_id"], ["id"])
