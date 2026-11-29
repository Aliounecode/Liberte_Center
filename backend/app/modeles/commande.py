"""Modèles Commande et CommandeProduit (restaurant)."""
from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.base_de_donnees import Base
from app.modeles.produit_menu import ProduitMenu
from app.modeles.utilisateur import Utilisateur


class Commande(Base):
    __tablename__ = "commandes"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('en_preparation','prete','servie','annulee')", name="ck_commandes_statut"
        ),
    )

    id_commande: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_client: Mapped[Optional[int]] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="RESTRICT")
    )
    client_nom: Mapped[Optional[str]] = mapped_column(String(150))
    id_vendeur: Mapped[int] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="RESTRICT")
    )
    date_commande: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    montant_total: Mapped[float] = mapped_column(Numeric(12, 2), default=0, server_default="0")
    statut: Mapped[str] = mapped_column(String(20), default="en_preparation", server_default="en_preparation")
    mode_paiement: Mapped[Optional[str]] = mapped_column(String(20))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    vendeur: Mapped[Utilisateur] = relationship(foreign_keys=[id_vendeur])
    lignes: Mapped[list["CommandeProduit"]] = relationship(
        back_populates="commande", cascade="all, delete-orphan"
    )


class CommandeProduit(Base):
    __tablename__ = "commande_produits"
    __table_args__ = (CheckConstraint("quantite > 0", name="ck_commande_produits_quantite"),)

    id_commande: Mapped[int] = mapped_column(
        ForeignKey("commandes.id_commande", ondelete="CASCADE"), primary_key=True
    )
    id_produit: Mapped[int] = mapped_column(
        ForeignKey("produits_menu.id_produit", ondelete="RESTRICT"), primary_key=True
    )
    quantite: Mapped[int] = mapped_column(Integer)
    # Prix figé au moment de la commande (historique des prix)
    prix_unitaire: Mapped[float] = mapped_column(Numeric(12, 2))

    commande: Mapped[Commande] = relationship(back_populates="lignes")
    produit: Mapped[ProduitMenu] = relationship()
