"""Modèle PointHistorique : trace des points de fidélité attribués."""
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.base_de_donnees import Base


class PointHistorique(Base):
    __tablename__ = "points_historique"

    id_point: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_client: Mapped[int] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="RESTRICT"), index=True
    )
    id_reservation: Mapped[Optional[int]] = mapped_column(
        ForeignKey("reservations.id_reservation", ondelete="SET NULL"), index=True
    )
    points: Mapped[int] = mapped_column(Integer)
    motif: Mapped[Optional[str]] = mapped_column(String(255))
    date_attribution: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
