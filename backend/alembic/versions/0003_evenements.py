"""événements : evenements, inscriptions_evenement, demandes_evenement

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "evenements",
        sa.Column("id_evenement", sa.Integer(), primary_key=True),
        sa.Column("titre", sa.String(150), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("date_debut", sa.DateTime(), nullable=False),
        sa.Column("date_fin", sa.DateTime(), nullable=False),
        sa.Column("lieu", sa.String(200)),
        sa.Column("id_espace", sa.Integer(), sa.ForeignKey("espaces.id_espace", ondelete="SET NULL")),
        sa.Column("prix", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("places_max", sa.Integer()),
        sa.Column("modalites", sa.Text()),
        sa.Column("inscription_ouverte", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("publie", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("photo_url", sa.String(500)),
        sa.Column("photo_public_id", sa.String(255)),
        sa.Column("id_createur", sa.Integer(), sa.ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL")),
        sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("date_fin >= date_debut", name="ck_evenements_dates"),
        sa.CheckConstraint("places_max IS NULL OR places_max > 0", name="ck_evenements_places"),
    )
    op.create_index("ix_evenements_date_debut", "evenements", ["date_debut"])

    op.create_table(
        "inscriptions_evenement",
        sa.Column("id_inscription", sa.Integer(), primary_key=True),
        sa.Column("id_evenement", sa.Integer(), sa.ForeignKey("evenements.id_evenement", ondelete="CASCADE"), nullable=False),
        sa.Column("nom", sa.String(150), nullable=False),
        sa.Column("telephone", sa.String(20), nullable=False),
        sa.Column("email", sa.String(150)),
        sa.Column("nb_places", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("message", sa.Text()),
        sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("nb_places > 0", name="ck_inscriptions_places"),
    )
    op.create_index("ix_inscriptions_evenement_id_evenement", "inscriptions_evenement", ["id_evenement"])

    op.create_table(
        "demandes_evenement",
        sa.Column("id_demande", sa.Integer(), primary_key=True),
        sa.Column("id_client", sa.Integer(), sa.ForeignKey("utilisateurs.id_utilisateur", ondelete="CASCADE"), nullable=False),
        sa.Column("titre", sa.String(150), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("date_souhaitee", sa.Date(), nullable=False),
        sa.Column("date_alternative", sa.Date()),
        sa.Column("heure_debut", sa.Time()),
        sa.Column("heure_fin", sa.Time()),
        sa.Column("nb_invites", sa.Integer(), nullable=False),
        sa.Column("budget", sa.Numeric(12, 2)),
        sa.Column("besoins", sa.Text()),
        sa.Column("telephone", sa.String(20), nullable=False),
        sa.Column("statut", sa.String(20), nullable=False, server_default="en_attente"),
        sa.Column("reponse_direction", sa.Text()),
        sa.Column("montant_propose", sa.Numeric(12, 2)),
        sa.Column("id_espace", sa.Integer(), sa.ForeignKey("espaces.id_espace", ondelete="SET NULL")),
        sa.Column("id_traiteur", sa.Integer(), sa.ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL")),
        sa.Column("date_traitement", sa.DateTime()),
        sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("nb_invites > 0", name="ck_demandes_invites"),
        sa.CheckConstraint("statut IN ('en_attente','acceptee','refusee','annulee')", name="ck_demandes_statut"),
    )
    op.create_index("ix_demandes_evenement_id_client", "demandes_evenement", ["id_client"])
    op.create_index("ix_demandes_evenement_statut", "demandes_evenement", ["statut"])


def downgrade() -> None:
    op.drop_table("demandes_evenement")
    op.drop_table("inscriptions_evenement")
    op.drop_table("evenements")
