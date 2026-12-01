"""Modèle Paiement (liés aux réservations)."""
from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.base_de_donnees import Base


class Paiement(Base):
    __tablename__ = "paiements"
    __table_args__ = (
        CheckConstraint("montant > 0", name="ck_paiements_montant"),
        CheckConstraint(
            "mode_paiement IN ('wave','orange_money','free_money','especes','virement')",
            name="ck_paiements_mode",
        ),
        CheckConstraint("type_paiement IN ('acompte','solde','total')", name="ck_paiements_type"),
        CheckConstraint("statut IN ('en_verification','confirme','rejete')", name="ck_paiements_statut"),
        # Un même identifiant de transaction ne peut servir qu'une fois par moyen de paiement
        Index(
            "uq_paiements_reference_mode", "mode_paiement", "reference", unique=True,
            postgresql_where=text("reference IS NOT NULL AND statut <> 'rejete'"),
        ),
    )

    id_paiement: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_reservation: Mapped[int] = mapped_column(
        ForeignKey("reservations.id_reservation", ondelete="RESTRICT"), index=True
    )
    montant: Mapped[float] = mapped_column(Numeric(12, 2))
    mode_paiement: Mapped[str] = mapped_column(String(20))
    type_paiement: Mapped[str] = mapped_column(String(10))
    statut: Mapped[str] = mapped_column(String(20), default="confirme", server_default="confirme")
    # Identifiant de transaction Wave / Orange Money (comparé par le gestionnaire à son relevé)
    reference: Mapped[Optional[str]] = mapped_column(String(100))
    telephone_payeur: Mapped[Optional[str]] = mapped_column(String(20))
    # 'en_verification' : déclaré par le client | 'confirme' : réception vérifiée | 'rejete' : argent non reçu
    id_verificateur: Mapped[Optional[int]] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL")
    )
    date_verification: Mapped[Optional[datetime]] = mapped_column(DateTime)
    motif_rejet: Mapped[Optional[str]] = mapped_column(Text)
    date_paiement: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
