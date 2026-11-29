"""ajout photo_public_id (identifiant Cloudinary) sur espaces et produits_menu

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("espaces", sa.Column("photo_public_id", sa.String(length=255), nullable=True))
    op.add_column("produits_menu", sa.Column("photo_public_id", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("produits_menu", "photo_public_id")
    op.drop_column("espaces", "photo_public_id")
