"""
Schémas Pydantic pour les réservations d'espaces de coworking.
"""
from datetime import date, datetime, time
from typing import Optional, Literal

from pydantic import BaseModel, Field, ConfigDict, model_validator


# --- Entrée : création d'une réservation par un client ---
class ReservationCreation(BaseModel):
    date_debut: date
    date_fin: date
    type_location: Literal["demi_journee", "journee", "mois"]
    creneau: Optional[Literal["matin", "apres_midi"]] = Field(
        None, description="Obligatoire pour une demi-journée : matin 09h-13h ou après-midi 14h-18h"
    )
    ids_espaces: list[int] = Field(..., min_length=1, description="Liste des espaces à réserver")

    @model_validator(mode="after")
    def verifier_creneau(self):
        if self.type_location == "demi_journee" and self.creneau is None:
            raise ValueError("Précisez le créneau : « matin » (09h–13h) ou « apres_midi » (14h–18h)")
        if self.type_location != "demi_journee":
            self.creneau = None
        return self

    @model_validator(mode="after")
    def verifier_dates(self):
        if self.date_fin < self.date_debut:
            raise ValueError("La date de fin doit être postérieure ou égale à la date de début")
        return self
    

# --- Entrée : création par le gestionnaire (au comptoir) ---
class ReservationComptoir(BaseModel):
    # Option A : client existant
    id_client: Optional[int] = None
    # Option B : client de passage
    client_nom: Optional[str] = Field(None, max_length=150)
    client_telephone: Optional[str] = Field(None, max_length=20)

    date_debut: date
    date_fin: date
    type_location: Literal["demi_journee", "journee", "mois"]
    creneau: Optional[Literal["matin", "apres_midi"]] = None
    ids_espaces: list[int] = Field(..., min_length=1)

    @model_validator(mode="after")
    def verifier_creneau(self):
        if self.type_location == "demi_journee" and self.creneau is None:
            raise ValueError("Précisez le créneau : « matin » (09h–13h) ou « apres_midi » (14h–18h)")
        if self.type_location != "demi_journee":
            self.creneau = None
        return self

    @model_validator(mode="after")
    def verifier(self):
        if self.date_fin < self.date_debut:
            raise ValueError("La date de fin doit être postérieure ou égale à la date de début")
        # Il faut SOIT un id_client, SOIT un nom de client de passage
        if self.id_client is None and not self.client_nom:
            raise ValueError("Indiquez un client existant ou le nom d'un client de passage")
        return self


# --- Entrée : validation / refus par le gestionnaire ---
class ReservationDecision(BaseModel):
    motif_annulation: Optional[str] = Field(None, description="Obligatoire en cas d'annulation")


# --- Sortie : espace résumé dans une réservation ---
class EspaceResume(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_espace: int
    nom: str
    type: str


# --- Sortie : réservation complète ---
class ReservationReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_reservation: int
    id_client: Optional[int] = None
    id_gestionnaire: Optional[int] = None
    client_nom: Optional[str] = None
    client_telephone: Optional[str] = None
    client_compte_nom: Optional[str] = None
    gestionnaire_nom: Optional[str] = None
    date_debut: date
    date_fin: date
    type_location: str
    creneau: Optional[str] = None
    heure_debut: Optional[time] = None
    heure_fin: Optional[time] = None
    statut: str
    montant_ht: float = 0
    montant_tva: float = 0
    montant_total: float  # TTC
    montant_acompte: Optional[float] = None  # 60% calculé
    date_creation: Optional[datetime] = None
    date_validation: Optional[datetime] = None
    motif_annulation: Optional[str] = None
    espaces: list[EspaceResume] = []


# --- Sortie : devis (prix HT, TVA, TTC) avant de réserver ---
class Devis(BaseModel):
    type_location: str
    creneau: Optional[str]
    heure_debut: time
    heure_fin: time
    nb_unites: int
    montant_ht: float
    taux_tva: float
    montant_tva: float
    montant_ttc: float
    montant_acompte: float  # 60 % du TTC
