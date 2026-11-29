"""Modèle LogAdmin : journal d'audit des actions sensibles."""
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.base_de_donnees import Base
from app.modeles.utilisateur import Utilisateur


class LogAdmin(Base):
    __tablename__ = "logs_admin"

    id_log: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_utilisateur: Mapped[Optional[int]] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(50), index=True)
    cible_type: Mapped[Optional[str]] = mapped_column(String(50))
    cible_id: Mapped[Optional[int]] = mapped_column(Integer)
    details: Mapped[Optional[str]] = mapped_column(Text)
    date_action: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    utilisateur: Mapped[Optional[Utilisateur]] = relationship()
