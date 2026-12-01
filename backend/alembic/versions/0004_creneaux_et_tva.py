"""créneaux horaires (09h-18h / matin 09h-13h / après-midi 14h-18h) et TVA 18 % sur les réservations

Les montants_total existants sont conservés tels quels (considérés TTC : ce que les clients ont déjà
payé ou doivent) ; HT et TVA en sont déduits. Les demi-journées existantes sont rattachées au matin.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("reservations", sa.Column("creneau", sa.String(20)))
    op.add_column("reservations", sa.Column("heure_debut", sa.Time()))
    op.add_column("reservations", sa.Column("heure_fin", sa.Time()))
    op.add_column("reservations", sa.Column("montant_ht", sa.Numeric(12, 2), nullable=False, server_default="0"))
    op.add_column("reservations", sa.Column("montant_tva", sa.Numeric(12, 2), nullable=False, server_default="0"))

    op.execute("""
        UPDATE reservations SET
            creneau = CASE WHEN type_location = 'demi_journee' THEN 'matin' END,
            heure_debut = '09:00',
            heure_fin = CASE WHEN type_location = 'demi_journee' THEN TIME '13:00' ELSE TIME '18:00' END,
            montant_ht = ROUND(montant_total / 1.18),
            montant_tva = montant_total - ROUND(montant_total / 1.18)
    """)

    op.alter_column("reservations", "heure_debut", nullable=False)
    op.alter_column("reservations", "heure_fin", nullable=False)
    op.create_check_constraint(
        "ck_reservations_creneau", "reservations", "creneau IS NULL OR creneau IN ('matin','apres_midi')"
    )


def downgrade() -> None:
    op.drop_constraint("ck_reservations_creneau", "reservations", type_="check")
    for colonne in ("montant_tva", "montant_ht", "heure_fin", "heure_debut", "creneau"):
        op.drop_column("reservations", colonne)
