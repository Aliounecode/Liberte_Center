"""Modèle Paiement (liés aux réservations)."""
from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, func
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
    )

    id_paiement: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_reservation: Mapped[int] = mapped_column(
        ForeignKey("reservations.id_reservation", ondelete="RESTRICT"), index=True
    )
    montant: Mapped[float] = mapped_column(Numeric(12, 2))
    mode_paiement: Mapped[str] = mapped_column(String(20))
    type_paiement: Mapped[str] = mapped_column(String(10))
    statut: Mapped[str] = mapped_column(String(20), default="confirme", server_default="confirme")
    reference: Mapped[Optional[str]] = mapped_column(String(100))
    date_paiement: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
