"""workflow : réservation 'confirmee' après vérification du paiement mobile

- reservations.statut accepte 'confirmee'
- paiements : statut 'en_verification' / 'confirme' / 'rejete', téléphone du payeur, vérificateur, motif de rejet
- un identifiant de transaction ne peut servir qu'une fois par moyen de paiement (hors paiements rejetés)
- les réservations validées dont l'acompte (60 % du TTC) est déjà payé passent à 'confirmee'

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _supprimer_checks_statut_reservations() -> None:
    """
    Supprime la contrainte CHECK sur reservations.statut QUELLE QUE SOIT son nom : une base créée avant
    Alembic (puis `alembic stamp 0001`) porte le nom généré par PostgreSQL (ex. reservations_statut_check),
    pas « ck_reservations_statut ».
    """
    op.execute("""
        DO $$
        DECLARE c record;
        BEGIN
            FOR c IN
                SELECT conname FROM pg_constraint
                WHERE conrelid = 'reservations'::regclass AND contype = 'c'
                  AND pg_get_constraintdef(oid) ILIKE '%statut%'
            LOOP
                EXECUTE format('ALTER TABLE reservations DROP CONSTRAINT %I', c.conname);
            END LOOP;
        END $$;
    """)


def _supprimer_checks_statut_paiements() -> None:
    """Supprime toute contrainte CHECK portant sur paiements.statut, quel que soit son nom."""
    op.execute("""
        DO $$
        DECLARE c record;
        BEGIN
            FOR c IN
                SELECT conname FROM pg_constraint
                WHERE conrelid = 'paiements'::regclass AND contype = 'c'
                  AND pg_get_constraintdef(oid) ILIKE '%statut%'
            LOOP
                EXECUTE format('ALTER TABLE paiements DROP CONSTRAINT %I', c.conname);
            END LOOP;
        END $$;
    """)


def upgrade() -> None:
    _supprimer_checks_statut_reservations()
    op.create_check_constraint(
        "ck_reservations_statut", "reservations",
        "statut IN ('en_attente','validee','confirmee','annulee','terminee')",
    )

    op.add_column("paiements", sa.Column("telephone_payeur", sa.String(20)))
    op.add_column("paiements", sa.Column(
        "id_verificateur", sa.Integer(), sa.ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL")))
    op.add_column("paiements", sa.Column("date_verification", sa.DateTime()))
    op.add_column("paiements", sa.Column("motif_rejet", sa.Text()))
    # Ancienne contrainte (base créée avant Alembic) : chk_statut_paiement n'autorisait que
    # 'en_attente','confirme','echoue','rembourse' et bloquerait 'en_verification'.
    _supprimer_checks_statut_paiements()
    # Reprise des anciens statuts : échoué / remboursé = argent non reçu (rejete) ; le reste était saisi par le
    # personnel, donc reçu (confirme)
    op.execute("UPDATE paiements SET statut = 'rejete' WHERE statut IN ('echoue','rembourse')")
    op.execute("UPDATE paiements SET statut = 'confirme' WHERE statut NOT IN ('en_verification','confirme','rejete')")
    op.create_check_constraint(
        "ck_paiements_statut", "paiements", "statut IN ('en_verification','confirme','rejete')"
    )
    op.create_index(
        "uq_paiements_reference_mode", "paiements", ["mode_paiement", "reference"], unique=True,
        postgresql_where=sa.text("reference IS NOT NULL AND statut <> 'rejete'"),
    )

    # Données existantes : acompte déjà payé => réservation confirmée
    op.execute("""
        UPDATE reservations r SET statut = 'confirmee'
        WHERE r.statut = 'validee' AND (
            SELECT COALESCE(SUM(p.montant), 0) FROM paiements p
            WHERE p.id_reservation = r.id_reservation AND p.statut = 'confirme'
        ) >= r.montant_total * 0.60 - 0.01
    """)


def downgrade() -> None:
    op.execute("UPDATE reservations SET statut = 'validee' WHERE statut = 'confirmee'")
    op.drop_index("uq_paiements_reference_mode", table_name="paiements")
    op.drop_constraint("ck_paiements_statut", "paiements", type_="check")
    for colonne in ("motif_rejet", "date_verification", "id_verificateur", "telephone_payeur"):
        op.drop_column("paiements", colonne)
    _supprimer_checks_statut_reservations()
    op.create_check_constraint(
        "ck_reservations_statut", "reservations", "statut IN ('en_attente','validee','annulee','terminee')"
    )