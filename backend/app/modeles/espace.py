"""Modèle Espace de coworking."""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.base_de_donnees import Base


class Espace(Base):
    __tablename__ = "espaces"
    __table_args__ = (CheckConstraint("capacite > 0", name="ck_espaces_capacite"),)

    id_espace: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    type: Mapped[str] = mapped_column(String(50))
    capacite: Mapped[int] = mapped_column(Integer)
    prix_jour: Mapped[float] = mapped_column(Numeric(12, 2))
    prix_demi_journee: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    prix_mois: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    description: Mapped[Optional[str]] = mapped_column(Text)
    equipements: Mapped[Optional[str]] = mapped_column(Text)
    disponible: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    photo_url: Mapped[Optional[str]] = mapped_column(String(500))
    # Identifiant Cloudinary de l'image (sert à la remplacer / supprimer)
    photo_public_id: Mapped[Optional[str]] = mapped_column(String(255))
    date_creation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
