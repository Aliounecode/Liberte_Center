"""
Schémas Pydantic pour les paiements des réservations.
"""
from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field, ConfigDict, model_validator


# --- Entrée : enregistrement d'un paiement par le gestionnaire ---
class PaiementCreation(BaseModel):
    id_reservation: int
    montant: float = Field(..., gt=0)
    mode_paiement: Literal["wave", "orange_money", "free_money", "especes", "virement"]
    type_paiement: Literal["acompte", "solde", "total"]
    reference: Optional[str] = Field(None, max_length=100)


# --- Entrée : paiement mobile déclaré par le client (Wave / Orange Money) ---
class PaiementDeclaration(BaseModel):
    id_reservation: int
    montant: float = Field(..., gt=0)
    mode_paiement: Literal["wave", "orange_money"]
    type_paiement: Literal["acompte", "solde", "total"]
    reference: str = Field(..., min_length=6, max_length=100, description="Identifiant de transaction")
    telephone_payeur: str = Field(..., min_length=6, max_length=20)


# --- Entrée : vérification par le gestionnaire ---
class PaiementVerification(BaseModel):
    accepte: bool
    montant_recu: Optional[float] = Field(None, gt=0, description="À renseigner si le montant reçu diffère")
    motif_rejet: Optional[str] = Field(None, max_length=500)

    @model_validator(mode="after")
    def verifier(self):
        if not self.accepte and not (self.motif_rejet or "").strip():
            raise ValueError("Indiquez pourquoi le paiement est refusé (ex. transaction introuvable)")
        return self


# --- Sortie : moyen de paiement mobile avec le numéro du gérant ---
class MoyenPaiement(BaseModel):
    mode_paiement: str
    libelle: str
    numero: Optional[str] = None
    titulaire: str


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
    telephone_payeur: Optional[str] = None
    date_paiement: Optional[datetime] = None
    date_verification: Optional[datetime] = None
    motif_rejet: Optional[str] = None


class PaiementAVerifier(PaiementReponse):
    """Paiement enrichi pour l'écran de vérification du gestionnaire."""
    client_nom: Optional[str] = None
    client_telephone: Optional[str] = None
    montant_reservation_ttc: float = 0
    statut_reservation: str = ""


# --- Sortie : état financier d'une réservation ---
class EtatFinancier(BaseModel):
    id_reservation: int
    montant_total: float
    montant_acompte_attendu: float   # 60 %
    montant_paye: float
    montant_en_verification: float = 0   # déclaré, pas encore vérifié
    montant_restant: float
    est_solde: bool                  # True si tout est payé
    acompte_verse: bool              # True si au moins l'acompte est payé
    paiements: list[PaiementReponse] = []