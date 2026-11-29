"""Schémas Pydantic : événements, inscriptions et demandes sur mesure."""
from datetime import date, datetime, time
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

TypeEvenement = Literal[
    "atelier_creatif", "evenement_prive", "experience_vr", "conference", "formation", "networking", "autre"
]
StatutTemporel = Literal["a_venir", "en_cours", "terminee"]


# ---------- Événements publiés par la direction ----------
class EvenementCreation(BaseModel):
    titre: str = Field(..., min_length=3, max_length=150)
    type: TypeEvenement = "autre"
    description: Optional[str] = None
    date_debut: datetime
    date_fin: datetime
    lieu: Optional[str] = Field(None, max_length=200)
    id_espace: Optional[int] = None
    prix: float = Field(0, ge=0)
    places_max: Optional[int] = Field(None, gt=0)
    modalites: Optional[str] = None
    inscription_ouverte: bool = True
    publie: bool = True

    @model_validator(mode="after")
    def verifier_dates(self):
        if self.date_fin < self.date_debut:
            raise ValueError("La fin doit être après le début")
        return self


class EvenementModification(BaseModel):
    titre: Optional[str] = Field(None, min_length=3, max_length=150)
    type: Optional[TypeEvenement] = None
    description: Optional[str] = None
    date_debut: Optional[datetime] = None
    date_fin: Optional[datetime] = None
    lieu: Optional[str] = Field(None, max_length=200)
    id_espace: Optional[int] = None
    prix: Optional[float] = Field(None, ge=0)
    places_max: Optional[int] = Field(None, gt=0)
    modalites: Optional[str] = None
    inscription_ouverte: Optional[bool] = None
    publie: Optional[bool] = None


class EvenementReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_evenement: int
    titre: str
    type: str
    description: Optional[str]
    date_debut: datetime
    date_fin: datetime
    lieu: Optional[str]
    id_espace: Optional[int]
    prix: float
    places_max: Optional[int]
    modalites: Optional[str]
    inscription_ouverte: bool
    publie: bool
    photo_url: Optional[str]
    # Renseignés par la route (somme des places réservées)
    places_prises: int = 0

    @computed_field
    @property
    def statut(self) -> StatutTemporel:
        """Calculé : « terminee » une fois la date de fin passée, « en_cours » pendant, sinon « a_venir »."""
        maintenant = datetime.now()
        if maintenant > self.date_fin:
            return "terminee"
        if maintenant >= self.date_debut:
            return "en_cours"
        return "a_venir"

    @computed_field
    @property
    def places_restantes(self) -> Optional[int]:
        if self.places_max is None:
            return None
        return max(self.places_max - self.places_prises, 0)


# ---------- Inscriptions ----------
class InscriptionCreation(BaseModel):
    nom: str = Field(..., min_length=2, max_length=150)
    telephone: str = Field(..., min_length=6, max_length=20)
    email: Optional[str] = Field(None, max_length=150)
    nb_places: int = Field(1, ge=1, le=20)
    message: Optional[str] = Field(None, max_length=500)


class InscriptionReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_inscription: int
    id_evenement: int
    nom: str
    telephone: str
    email: Optional[str]
    nb_places: int
    message: Optional[str]
    date_creation: datetime


# ---------- Demandes d'événement sur mesure ----------
class DemandeCreation(BaseModel):
    titre: str = Field(..., min_length=3, max_length=150)
    type: TypeEvenement = "autre"
    description: str = Field(..., min_length=10)
    date_souhaitee: date
    date_alternative: Optional[date] = None
    heure_debut: Optional[time] = None
    heure_fin: Optional[time] = None
    nb_invites: int = Field(..., gt=0, le=2000)
    budget: Optional[float] = Field(None, ge=0)
    besoins: Optional[str] = None
    telephone: str = Field(..., min_length=6, max_length=20)

    @model_validator(mode="after")
    def verifier(self):
        if self.date_souhaitee < date.today():
            raise ValueError("La date souhaitée ne peut pas être dans le passé")
        if self.heure_debut and self.heure_fin and self.heure_fin <= self.heure_debut:
            raise ValueError("L'heure de fin doit être après l'heure de début")
        return self


class DemandeTraitement(BaseModel):
    statut: Literal["acceptee", "refusee"]
    reponse_direction: Optional[str] = None
    montant_propose: Optional[float] = Field(None, ge=0)
    id_espace: Optional[int] = None

    @model_validator(mode="after")
    def verifier(self):
        if self.statut == "refusee" and not (self.reponse_direction or "").strip():
            raise ValueError("Indiquez le motif du refus")
        return self


class DemandeReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_demande: int
    id_client: int
    titre: str
    type: str
    description: str
    date_souhaitee: date
    date_alternative: Optional[date]
    heure_debut: Optional[time]
    heure_fin: Optional[time]
    nb_invites: int
    budget: Optional[float]
    besoins: Optional[str]
    telephone: str
    statut: str
    reponse_direction: Optional[str]
    montant_propose: Optional[float]
    id_espace: Optional[int]
    date_traitement: Optional[datetime]
    date_creation: datetime
    client_nom: Optional[str] = None
