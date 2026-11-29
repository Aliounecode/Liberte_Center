"""Modèles liés aux événements : événements publiés par la direction, inscriptions, demandes sur mesure des clients."""
from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, Time, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.base_de_donnees import Base


class Evenement(Base):
    """Événement organisé par Liberté Center, visible publiquement sur la landing page."""
    __tablename__ = "evenements"
    __table_args__ = (
        CheckConstraint("date_fin >= date_debut", name="ck_evenements_dates"),
        CheckConstraint("places_max IS NULL OR places_max > 0", name="ck_evenements_places"),
    )

    id_evenement: Mapped[int] = mapped_column(Integer, primary_key=True)
    titre: Mapped[str] = mapped_column(String(150))
    type: Mapped[str] = mapped_column(String(50))
    description: Mapped[Optional[str]] = mapped_column(Text)
    date_debut: Mapped[datetime] = mapped_column(DateTime, index=True)
    date_fin: Mapped[datetime] = mapped_column(DateTime)
    lieu: Mapped[Optional[str]] = mapped_column(String(200))
    id_espace: Mapped[Optional[int]] = mapped_column(ForeignKey("espaces.id_espace", ondelete="SET NULL"))
    prix: Mapped[float] = mapped_column(Numeric(12, 2), default=0, server_default="0")  # 0 = gratuit
    places_max: Mapped[Optional[int]] = mapped_column(Integer)  # NULL = illimité
    modalites: Mapped[Optional[str]] = mapped_column(Text)  # conditions de participation fixées par le gestionnaire
    inscription_ouverte: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    publie: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    photo_url: Mapped[Optional[str]] = mapped_column(String(500))
    photo_public_id: Mapped[Optional[str]] = mapped_column(String(255))
    id_createur: Mapped[Optional[int]] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL")
    )
    date_creation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class InscriptionEvenement(Base):
    """Inscription d'un visiteur (connecté ou non) à un événement."""
    __tablename__ = "inscriptions_evenement"
    __table_args__ = (CheckConstraint("nb_places > 0", name="ck_inscriptions_places"),)

    id_inscription: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_evenement: Mapped[int] = mapped_column(
        ForeignKey("evenements.id_evenement", ondelete="CASCADE"), index=True
    )
    nom: Mapped[str] = mapped_column(String(150))
    telephone: Mapped[str] = mapped_column(String(20))
    email: Mapped[Optional[str]] = mapped_column(String(150))
    nb_places: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    message: Mapped[Optional[str]] = mapped_column(Text)
    date_creation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class DemandeEvenement(Base):
    """Demande d'événement sur mesure faite par un client, à étudier par la direction."""
    __tablename__ = "demandes_evenement"
    __table_args__ = (
        CheckConstraint("nb_invites > 0", name="ck_demandes_invites"),
        CheckConstraint(
            "statut IN ('en_attente','acceptee','refusee','annulee')", name="ck_demandes_statut"
        ),
    )

    id_demande: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_client: Mapped[int] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="CASCADE"), index=True
    )
    titre: Mapped[str] = mapped_column(String(150))
    type: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(Text)
    date_souhaitee: Mapped[date] = mapped_column(Date)
    date_alternative: Mapped[Optional[date]] = mapped_column(Date)
    heure_debut: Mapped[Optional[time]] = mapped_column(Time)
    heure_fin: Mapped[Optional[time]] = mapped_column(Time)
    nb_invites: Mapped[int] = mapped_column(Integer)
    budget: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    besoins: Mapped[Optional[str]] = mapped_column(Text)  # matériel, traiteur, sono, VR, etc.
    telephone: Mapped[str] = mapped_column(String(20))
    statut: Mapped[str] = mapped_column(String(20), default="en_attente", server_default="en_attente", index=True)
    reponse_direction: Mapped[Optional[str]] = mapped_column(Text)
    montant_propose: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    id_espace: Mapped[Optional[int]] = mapped_column(ForeignKey("espaces.id_espace", ondelete="SET NULL"))
    id_traiteur: Mapped[Optional[int]] = mapped_column(
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL")
    )
    date_traitement: Mapped[Optional[datetime]] = mapped_column(DateTime)
    date_creation: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
