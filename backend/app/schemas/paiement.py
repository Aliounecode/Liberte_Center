"""
Schémas Pydantic pour les paiements des réservations.
"""
from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field, ConfigDict


# --- Entrée : enregistrement d'un paiement par le gestionnaire ---
class PaiementCreation(BaseModel):
    id_reservation: int
    montant: float = Field(..., gt=0)
    mode_paiement: Literal["wave", "orange_money", "free_money", "especes", "virement"]
    type_paiement: Literal["acompte", "solde", "total"]
    reference: Optional[str] = Field(None, max_length=100)


# --- Sortie : paiement ---
class PaiementReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_paiement: int
    id_reservation: int
    montant: float
    mode_paiement: str
    type_paiement: str
    statut: str
    reference: Optional[str] = None
    date_paiement: Optional[datetime] = None


# --- Sortie : état financier d'une réservation ---
class EtatFinancier(BaseModel):
    id_reservation: int
    montant_total: float
    montant_acompte_attendu: float   # 60 %
    montant_paye: float
    montant_restant: float
    est_solde: bool                  # True si tout est payé
    acompte_verse: bool              # True si au moins l'acompte est payé
    paiements: list[PaiementReponse] = []