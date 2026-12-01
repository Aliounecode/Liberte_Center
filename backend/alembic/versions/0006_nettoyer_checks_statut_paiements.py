"""supprime l'ancien CHECK paiements.statut (chk_statut_paiement) hérité du schéma d'avant Alembic

Pour les bases où 0005 a déjà été appliquée alors que l'ancienne contrainte bloquait encore le statut
'en_verification'. Idempotent : ne fait rien si seule ck_paiements_statut subsiste.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-01
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        DO $$
        DECLARE c record;
        BEGIN
            FOR c IN
                SELECT conname FROM pg_constraint
                WHERE conrelid = 'paiements'::regclass AND contype = 'c'
                  AND pg_get_constraintdef(oid) ILIKE '%statut%'
                  AND conname <> 'ck_paiements_statut'
            LOOP
                EXECUTE format('ALTER TABLE paiements DROP CONSTRAINT %I', c.conname);
            END LOOP;
        END $$;
    """)


def downgrade() -> None:
    pass  # l'ancienne contrainte était incompatible avec le workflow : on ne la recrée pas