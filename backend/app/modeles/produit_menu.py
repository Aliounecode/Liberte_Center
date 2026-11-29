"""Modèle ProduitMenu (carte du Café L'Envol)."""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.base_de_donnees import Base


class ProduitMenu(Base):
    __tablename__ = "produits_menu"
    __table_args__ = (CheckConstraint("stock_actuel >= 0", name="ck_produits_stock"),)

    id_produit: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)
    prix: Mapped[float] = mapped_column(Numeric(12, 2))
    categorie: Mapped[str] = mapped_column(String(50), index=True)
    disponible: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    photo_url: Mapped[Optional[str]] = mapped_column(String(500))
    photo_public_id: Mapped[Optional[str]] = mapped_column(String(255))
    stock_actuel: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    seuil_alerte: Mapped[int] = mapped_column(Integer, default=5, server_default="5")
    date_creation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
