"""Modèles Reservation et table d'association reservations_espaces."""
from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import (
    CheckConstraint, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Table, Text, Time, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.base_de_donnees import Base
from app.modeles.espace import Espace
from app.modeles.utilisateur import Utilisateur

# Table d'association many-to-many Réservation <-> Espace
reservations_espaces = Table(
    "reservations_espaces",
    Base.metadata,
    Column("id_reservation", Integer, ForeignKey("reservations.id_reservation", ondelete="CASCADE"), primary_key=True),
    Column("id_espace", Integer, ForeignKey("espaces.id_espace", ondelete="RESTRICT"), primary_key=True),
)


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint("date_fin >= date_debut", name="ck_reservations_dates"),
        CheckConstraint("type_location IN ('demi_journee','journee','mois')", name="ck_reservations_type"),
        CheckConstraint("creneau IS NULL OR creneau IN ('matin','apres_midi')", name="ck_reservations_creneau"),
        CheckConstraint(
            "statut IN ('en_attente','validee','confirmee','annulee','terminee')", name="ck_reservations_statut"
        ),
    )

    id_reservation: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_client: Mapped[Optional[int]] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="RESTRICT"), index=True
    )
    client_nom: Mapped[Optional[str]] = mapped_column(String(150))
    client_telephone: Mapped[Optional[str]] = mapped_column(String(20))
    id_gestionnaire: Mapped[Optional[int]] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="RESTRICT")
    )
    date_debut: Mapped[date] = mapped_column(Date)
    date_fin: Mapped[date] = mapped_column(Date)
    type_location: Mapped[str] = mapped_column(String(20))
    # Demi-journée : 'matin' (09h-13h) ou 'apres_midi' (14h-18h). NULL pour journée / mois.
    creneau: Mapped[Optional[str]] = mapped_column(String(20))
    heure_debut: Mapped[time] = mapped_column(Time)
    heure_fin: Mapped[time] = mapped_column(Time)
    statut: Mapped[str] = mapped_column(String(20), default="en_attente", server_default="en_attente", index=True)
    # Montants en FCFA : HT + TVA (18 %) = TTC. `montant_total` est le TTC, c'est le montant réellement dû.
    montant_ht: Mapped[float] = mapped_column(Numeric(12, 2), default=0, server_default="0")
    montant_tva: Mapped[float] = mapped_column(Numeric(12, 2), default=0, server_default="0")
    montant_total: Mapped[float] = mapped_column(Numeric(12, 2), default=0, server_default="0")
    date_creation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    date_validation: Mapped[Optional[datetime]] = mapped_column(DateTime)
    motif_annulation: Mapped[Optional[str]] = mapped_column(Text)

    client: Mapped[Optional[Utilisateur]] = relationship(foreign_keys=[id_client])
    gestionnaire: Mapped[Optional[Utilisateur]] = relationship(foreign_keys=[id_gestionnaire])
    espaces: Mapped[list[Espace]] = relationship(secondary=reservations_espaces, order_by=Espace.nom)
