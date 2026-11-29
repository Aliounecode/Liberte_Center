"""Modèle Utilisateur (clients, gestionnaires, vendeurs, admins)."""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.base_de_donnees import Base


class Utilisateur(Base):
    __tablename__ = "utilisateurs"
    __table_args__ = (
        CheckConstraint("role IN ('client','gestionnaire','vendeur','admin')", name="ck_utilisateurs_role"),
    )

    id_utilisateur: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mot_de_passe: Mapped[str] = mapped_column(String(255))
    telephone: Mapped[Optional[str]] = mapped_column(String(20))
    role: Mapped[str] = mapped_column(String(20), default="client", server_default="client")
    actif: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    points_fidelite: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    date_inscription: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    derniere_connexion: Mapped[Optional[datetime]] = mapped_column(DateTime)

    @property
    def nom_complet(self) -> str:
        return f"{self.prenom} {self.nom}"
